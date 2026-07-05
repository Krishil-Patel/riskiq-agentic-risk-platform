from __future__ import annotations

from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from dataclasses import dataclass
from typing import Any, Literal, TypeVar, cast

from langchain.agents import create_agent
from langchain.agents.middleware import after_model, before_model
from langchain.agents.middleware.types import AgentMiddleware, AgentState
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from pydantic import BaseModel

import os

import risk_intelligence_ai.app.settings  # noqa: F401 — load .env
from risk_intelligence_ai.shared.observability.kill_switch import assert_llm_allowed
from risk_intelligence_ai.shared.observability.token_budget import TokenBudget

AnalystRole = Literal["investigator", "admin", "viewer"]
T = TypeVar("T", bound=BaseModel)


@dataclass(frozen=True)
class AgentInvocationContext:
    case_id: str
    run_id: str
    thread_id: str | None = None
    analyst_id: str | None = None
    prompt_version: str = "v1"
    retry_count: int = 0
    risk_tier: str | None = None
    role: AnalystRole = "investigator"
    policy_text: str = ""


def _execution_payload(
    ctx: AgentInvocationContext,
    runtime: Runtime[AgentInvocationContext],
    *,
    status: str,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "run_id": ctx.run_id,
        "status": status,
        "prompt_version": ctx.prompt_version,
    }
    if ctx.analyst_id:
        payload["analyst_id"] = ctx.analyst_id

    info = runtime.execution_info
    if info is not None:
        payload["thread_id"] = info.thread_id
        payload["attempt"] = getattr(info, "attempt", info.node_attempt)
        payload["execution_run_id"] = info.run_id
    elif ctx.thread_id:
        payload["thread_id"] = ctx.thread_id

    return payload


def _log_llm_audit(
    ctx: AgentInvocationContext,
    runtime: Runtime[AgentInvocationContext],
    action: str,
    *,
    status: str,
) -> None:
    from risk_intelligence_ai.app.bootstrap import get_container

    get_container().audit_logger.log(
        ctx.case_id,
        action,
        payload=_execution_payload(ctx, runtime, status=status),
    )


@before_model
def audit_llm_call_start(
    state: AgentState[Any],
    runtime: Runtime[AgentInvocationContext],
) -> dict[str, Any] | None:
    ctx = runtime.context
    if not isinstance(ctx, AgentInvocationContext):
        return None
    _log_llm_audit(ctx, runtime, "llm_call_start", status="started")
    return None


@after_model
def audit_llm_call_complete(
    state: AgentState[Any],
    runtime: Runtime[AgentInvocationContext],
) -> dict[str, Any] | None:
    ctx = runtime.context
    if not isinstance(ctx, AgentInvocationContext):
        return None
    _log_llm_audit(ctx, runtime, "llm_call_complete", status="completed")
    return None


def invoke_structured(
    llm: BaseChatModel,
    schema: type[T],
    messages: list,
    *,
    context: AgentInvocationContext | None = None,
    timeout: int | None = None,
    token_budget: TokenBudget | None = None,
    middleware: Sequence[AgentMiddleware[Any, AgentInvocationContext, Any]] | None = None,
) -> T:
    assert_llm_allowed()
    timeout = timeout if timeout is not None else int(os.environ["LLM_TIMEOUT_SECONDS"])
    budget = token_budget or TokenBudget()

    system_prompt = None
    agent_messages = messages

    if messages and isinstance(messages[0], SystemMessage):
        content = messages[0].content
        system_prompt = content if isinstance(content, str) else str(content)
        agent_messages = messages[1:]
        budget.estimate_and_charge(system_prompt)

    for msg in agent_messages:
        content = getattr(msg, "content", "")
        budget.estimate_and_charge(content if isinstance(content, str) else str(content))

    agent_middleware: list[AgentMiddleware[Any, AgentInvocationContext, Any]] = (
        cast(
            list[AgentMiddleware[Any, AgentInvocationContext, Any]],
            list(middleware),
        )
        if middleware is not None
        else []
    )
    agent = create_agent(
        model=llm,
        tools=[],
        system_prompt=system_prompt,
        response_format=schema,
        context_schema=AgentInvocationContext,
        middleware=agent_middleware,
    )

    invoke_input: Any = {"messages": agent_messages}
    invoke_config: RunnableConfig | None = None
    if context is not None and context.thread_id:
        invoke_config = {"configurable": {"thread_id": context.thread_id}}

    def _run_agent() -> dict:
        if context is not None:
            return agent.invoke(invoke_input, invoke_config, context=context)
        return agent.invoke(invoke_input, invoke_config)

    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(_run_agent)
        try:
            result = future.result(timeout=timeout)
        except FuturesTimeoutError as exc:
            raise TimeoutError(f"LLM call timed out after {timeout}s") from exc

    response = result["structured_response"]
    if isinstance(response, schema):
        budget.estimate_and_charge(response.model_dump_json())
        return response
    validated = schema.model_validate(response)
    budget.estimate_and_charge(validated.model_dump_json())
    return validated
