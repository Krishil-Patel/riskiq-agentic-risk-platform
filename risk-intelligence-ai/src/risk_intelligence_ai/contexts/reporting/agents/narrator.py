from __future__ import annotations

import os
from typing import Any, cast

from langchain.agents.middleware import dynamic_prompt
from langchain.agents.middleware.types import AgentMiddleware, ModelRequest

import risk_intelligence_ai.app.settings  # noqa: F401 — load .env
from risk_intelligence_ai.contexts.reporting.domain.models import ReportNarrativeDraft
from risk_intelligence_ai.contexts.reporting.graph.nodes._audit import REPORTING_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.reporting.graph.nodes._deps import get_policy_repository
from risk_intelligence_ai.contexts.reporting.graph.state import ReportingState
from risk_intelligence_ai.contexts.reporting.prompts.narrative import build_narrative_messages
from risk_intelligence_ai.platform.llm.factory import get_chat_model
from risk_intelligence_ai.platform.llm.invoke import (
    AgentInvocationContext,
    audit_llm_call_complete,
    audit_llm_call_start,
    invoke_structured,
)

REPORTING_SYSTEM_POLICY = """You are a reporting assistant for management commentary drafts.
Use only authoritative report values provided in the user message.
Every figure must map to a dataset and reporting period.
Do not recompute metrics or invent numbers.
Produce narrative summaries and key_movements for reporting-owner review only."""


def build_reporting_system_prompt(ctx: AgentInvocationContext) -> str:
    parts = [
        REPORTING_SYSTEM_POLICY,
        f"Policy version: {ctx.prompt_version}.",
    ]
    if ctx.retry_count > 0:
        parts.append(
            f"This is retry attempt {ctx.retry_count}. Correct grounding issues noted in the user message."
        )
    if ctx.policy_text:
        parts.append(f"Compliance policies:\n{ctx.policy_text}")
    return "\n".join(parts)


@dynamic_prompt
def reporting_system_prompt(request: ModelRequest) -> str:
    ctx = request.runtime.context
    if not isinstance(ctx, AgentInvocationContext):
        return REPORTING_SYSTEM_POLICY
    return build_reporting_system_prompt(ctx)


def select_narrator_model(state: ReportingState) -> str:
    base = state.model_name or os.environ["DEFAULT_MODEL_NAME"]
    upgrade = os.environ["RETRY_MODEL_NAME"] or base
    if state.retry_count > 0:
        return upgrade
    return base


def narrator_middleware() -> list[AgentMiddleware[Any, AgentInvocationContext, Any]]:
    return cast(
        list[AgentMiddleware[Any, AgentInvocationContext, Any]],
        [
            audit_llm_call_start,
            audit_llm_call_complete,
            reporting_system_prompt,
        ],
    )


def run(state: ReportingState) -> ReportNarrativeDraft:
    policy_id = f"reporting_{state.prompt_version}"
    policy_text = get_policy_repository().get_policy_text(policy_id)
    messages = build_narrative_messages(state)
    model_name = select_narrator_model(state)
    llm = get_chat_model(model_name, temperature=0)
    context = AgentInvocationContext(
        case_id=REPORTING_AUDIT_CASE_ID,
        run_id=state.run_id,
        thread_id=state.thread_id,
        prompt_version=state.prompt_version,
        retry_count=state.retry_count,
        policy_text=policy_text,
    )
    return invoke_structured(
        llm,
        ReportNarrativeDraft,
        messages,
        context=context,
        middleware=narrator_middleware(),
    )
