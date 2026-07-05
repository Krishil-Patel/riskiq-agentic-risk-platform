from __future__ import annotations

import os
from typing import Any, cast

from langchain.agents.middleware import PIIMiddleware, dynamic_prompt
from langchain.agents.middleware.types import AgentMiddleware, ModelRequest

import risk_intelligence_ai.app.settings  # noqa: F401 — load .env
from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import AnomalyExplanationDraft
from risk_intelligence_ai.contexts.anomaly_investigation.graph.state import AnomalyState
from risk_intelligence_ai.contexts.anomaly_investigation.prompts.explanation import build_explanation_messages
from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository
from risk_intelligence_ai.platform.llm.factory import get_chat_model
from risk_intelligence_ai.platform.llm.invoke import (
    AgentInvocationContext,
    audit_llm_call_complete,
    audit_llm_call_start,
    invoke_structured,
)
from risk_intelligence_ai.shared.security.pii_redactor import mask_pii_dict

ANOMALY_EXPLANATION_SYSTEM_POLICY = """You are an anomaly investigation assistant. Your job is to explain why behavior is unusual for analyst review only. Compare customer baseline and peer-group context. Present hypotheses, not conclusions. You must NOT declare fraud. You must cite evidence using the exact evidence ids provided. Include data-quality or operational-error alternatives when evidence is weak."""

_ROLE_INSTRUCTIONS: dict[str, str] = {
    "investigator": "Write for an internal analyst reviewing unusual behavior.",
    "admin": "Include thorough detail suitable for audit review.",
    "viewer": "Use read-only language; do not imply any action was taken on the case.",
}


def _anomaly_score_instruction(anomaly_score: float | None) -> str:
    if anomaly_score is not None and anomaly_score >= 0.75:
        return "This is a high anomaly score; be precise and conservative in language."
    if anomaly_score is not None:
        return f"Anomaly score is {anomaly_score:.2f}; maintain standard investigation tone."
    return "Anomaly score is unknown; stay conservative and evidence-based."


def build_anomaly_explanation_system_prompt(ctx: AgentInvocationContext) -> str:
    anomaly_score: float | None = None
    if ctx.risk_tier is not None:
        try:
            anomaly_score = float(ctx.risk_tier)
        except ValueError:
            anomaly_score = None

    parts = [
        ANOMALY_EXPLANATION_SYSTEM_POLICY,
        f"Policy version: {ctx.prompt_version}.",
        _ROLE_INSTRUCTIONS.get(ctx.role, _ROLE_INSTRUCTIONS["investigator"]),
        _anomaly_score_instruction(anomaly_score),
    ]

    if ctx.retry_count > 0:
        parts.append(
            f"""This is retry attempt {ctx.retry_count}. Correct citation and compliance issues noted in the user message."""
        )

    if ctx.policy_text:
        parts.append(f"""Compliance policies:
{ctx.policy_text}""")

    return "\n".join(parts)


@dynamic_prompt
def anomaly_explanation_system_prompt(request: ModelRequest) -> str:
    ctx = request.runtime.context
    if not isinstance(ctx, AgentInvocationContext):
        return ANOMALY_EXPLANATION_SYSTEM_POLICY
    return build_anomaly_explanation_system_prompt(ctx)


def select_explainer_model(state: AnomalyState) -> str:
    base = state.model_name or os.environ["DEFAULT_MODEL_NAME"]
    upgrade = os.environ["RETRY_MODEL_NAME"] or base

    if state.retry_count > 0:
        return upgrade

    case = state.case
    if case is not None and case.anomaly_score >= 0.75:
        return upgrade

    return base


def explainer_middleware() -> list[AgentMiddleware[Any, AgentInvocationContext, Any]]:
    return cast(
        list[AgentMiddleware[Any, AgentInvocationContext, Any]],
        [
            audit_llm_call_start,
            audit_llm_call_complete,
            anomaly_explanation_system_prompt,
            PIIMiddleware(
                "email",
                strategy="redact",
                apply_to_input=True,
                apply_to_output=True,
            ),
            PIIMiddleware(
                "credit_card",
                strategy="mask",
                apply_to_input=True,
            ),
            PIIMiddleware(
                "ip",
                strategy="redact",
                apply_to_input=True,
            ),
        ],
    )


def run(state: AnomalyState) -> AnomalyExplanationDraft:
    masked_evidence = [mask_pii_dict(item.model_dump()) for item in state.evidence]
    anomaly_score = state.case.anomaly_score if state.case else None
    policy_id = f"anomaly_explanation_{state.prompt_version}"
    policy_text = PolicyRepository().get_policy_text(policy_id)
    baseline_comparison = (
        state.baseline_comparison.model_dump() if state.baseline_comparison else None
    )

    messages = build_explanation_messages(
        case_id=state.case_id,
        anomaly_score=anomaly_score,
        customer_first_name=state.case.customer_first_name if state.case else None,
        baseline_comparison=baseline_comparison,
        masked_evidence=masked_evidence,
        validation_errors=state.validation_errors or None,
        memory_context=state.memory_context,
        retry_count=state.retry_count,
    )

    model_name = select_explainer_model(state)
    llm = get_chat_model(model_name, temperature=0)
    context = AgentInvocationContext(
        case_id=state.case_id,
        run_id=state.run_id,
        thread_id=state.thread_id,
        prompt_version=state.prompt_version,
        retry_count=state.retry_count,
        risk_tier=f"{anomaly_score:.4f}" if anomaly_score is not None else None,
        policy_text=policy_text,
    )
    return invoke_structured(
        llm,
        AnomalyExplanationDraft,
        messages,
        context=context,
        middleware=explainer_middleware(),
    )
