from __future__ import annotations

import os
from typing import Any, cast

from langchain.agents.middleware import dynamic_prompt
from langchain.agents.middleware.types import AgentMiddleware, ModelRequest

import risk_intelligence_ai.app.settings  # noqa: F401 — load .env
from risk_intelligence_ai.contexts.forecast_explanation.domain.models import ForecastExplanationDraft
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._audit import FORECAST_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._deps import get_policy_repository
from risk_intelligence_ai.contexts.forecast_explanation.graph.state import ForecastState
from risk_intelligence_ai.contexts.forecast_explanation.prompts.variance import build_variance_messages
from risk_intelligence_ai.platform.llm.factory import get_chat_model
from risk_intelligence_ai.platform.llm.invoke import (
    AgentInvocationContext,
    audit_llm_call_complete,
    audit_llm_call_start,
    invoke_structured,
)

FORECAST_EXPLANATION_SYSTEM_POLICY = """You are a forecast explanation assistant for reporting review only.
Explain forecast versus actual variance using only the authoritative values provided.
Identify key drivers, seasonality patterns, and significant variance in narrative form.
Do not re-forecast, project future values, or invent numbers.
Use advisory language only; this is not a published report."""


def build_forecast_explanation_system_prompt(ctx: AgentInvocationContext) -> str:
    parts = [
        FORECAST_EXPLANATION_SYSTEM_POLICY,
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
def forecast_explanation_system_prompt(request: ModelRequest) -> str:
    ctx = request.runtime.context
    if not isinstance(ctx, AgentInvocationContext):
        return FORECAST_EXPLANATION_SYSTEM_POLICY
    return build_forecast_explanation_system_prompt(ctx)


def select_explainer_model(state: ForecastState) -> str:
    base = state.model_name or os.environ["DEFAULT_MODEL_NAME"]
    upgrade = os.environ["RETRY_MODEL_NAME"] or base
    if state.retry_count > 0:
        return upgrade
    return base


def explainer_middleware() -> list[AgentMiddleware[Any, AgentInvocationContext, Any]]:
    return cast(
        list[AgentMiddleware[Any, AgentInvocationContext, Any]],
        [
            audit_llm_call_start,
            audit_llm_call_complete,
            forecast_explanation_system_prompt,
        ],
    )


def run(state: ForecastState) -> ForecastExplanationDraft:
    forecast_run = state.forecast_run
    policy_id = f"forecast_explanation_{state.prompt_version}"
    policy_text = get_policy_repository().get_policy_text(policy_id)

    messages = build_variance_messages(
        forecast_run_id=state.forecast_run_id,
        horizon=state.horizon,
        metric=forecast_run.metric if forecast_run else "txn_count",
        unit=forecast_run.unit if forecast_run else "count",
        batch_execution_id=forecast_run.batch_execution_id if forecast_run else "",
        residuals=[row.model_dump() for row in state.residuals],
        drivers=[driver.model_dump() for driver in state.drivers],
        validation_errors=state.validation_errors or None,
        reference_guidance=state.reference_guidance,
        memory_context=state.memory_context,
        retry_count=state.retry_count,
    )

    model_name = select_explainer_model(state)
    llm = get_chat_model(model_name, temperature=0)
    context = AgentInvocationContext(
        case_id=FORECAST_AUDIT_CASE_ID,
        run_id=state.run_id,
        thread_id=state.thread_id,
        prompt_version=state.prompt_version,
        retry_count=state.retry_count,
        policy_text=policy_text,
    )
    return invoke_structured(
        llm,
        ForecastExplanationDraft,
        messages,
        context=context,
        middleware=explainer_middleware(),
    )
