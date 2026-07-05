from __future__ import annotations

import os
from typing import Any, cast

from langchain.agents.middleware import PIIMiddleware, dynamic_prompt
from langchain.agents.middleware.types import AgentMiddleware, ModelRequest

import risk_intelligence_ai.app.settings  # noqa: F401 — load .env
from risk_intelligence_ai.contexts.fraud_investigation.domain.models import NarrativeDraft
from risk_intelligence_ai.contexts.fraud_investigation.graph.state import FraudState
from risk_intelligence_ai.contexts.fraud_investigation.prompts.narrative import build_narrative_messages
from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository
from risk_intelligence_ai.platform.llm.factory import get_chat_model
from risk_intelligence_ai.platform.llm.invoke import (
    AgentInvocationContext,
    audit_llm_call_complete,
    audit_llm_call_start,
    invoke_structured,
)
from risk_intelligence_ai.shared.security.pii_redactor import mask_pii_dict

FRAUD_NARRATIVE_SYSTEM_POLICY = """You are a fraud investigator. Your job is to produce a draft summary and narrative for the analyst's review only. You must NOT declare fraud or approve/decline a payment. You must cite evidence using the exact evidence ids that have been provided to you. Your main focus should be summary, factors, and narratives."""

_ROLE_INSTRUCTIONS: dict[str, str] = {
    "investigator": "Write for an internal fraud analyst conducting case review.",
    "admin": "Include thorough detail suitable for audit review.",
    "viewer": "Use read-only language; do not imply any action was taken on the case.",
}


def _risk_tier_instruction(risk_tier: str | None) -> str:
    if risk_tier in {"Tier1", "Tier2"}:
        return "This is a high-priority case; be precise and conservative in language."
    if risk_tier:
        return f"Case risk tier is {risk_tier}; maintain standard investigation tone."
    return "Risk tier is unknown; stay conservative and evidence-based."


def build_fraud_narrative_system_prompt(ctx: AgentInvocationContext) -> str:
    parts = [
        FRAUD_NARRATIVE_SYSTEM_POLICY,
        f"Policy version: {ctx.prompt_version}.",
        _ROLE_INSTRUCTIONS.get(ctx.role, _ROLE_INSTRUCTIONS["investigator"]),
        _risk_tier_instruction(ctx.risk_tier),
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
def fraud_narrative_system_prompt(request: ModelRequest) -> str:
    ctx = request.runtime.context
    if not isinstance(ctx, AgentInvocationContext):
        return FRAUD_NARRATIVE_SYSTEM_POLICY
    return build_fraud_narrative_system_prompt(ctx)


def select_narrative_model(state: FraudState) -> str:
    base = state.model_name or os.environ["DEFAULT_MODEL_NAME"]
    upgrade = os.environ["RETRY_MODEL_NAME"] or base

    if state.retry_count > 0:
        return upgrade

    case = state.case
    if case is not None and case.fraud_score >= 0.8 and len(case.rule_hits) >= 2:
        return upgrade

    return base


def narrative_middleware() -> list[AgentMiddleware[Any, AgentInvocationContext, Any]]:
    return cast(
        list[AgentMiddleware[Any, AgentInvocationContext, Any]],
        [
            audit_llm_call_start,
            audit_llm_call_complete,
            fraud_narrative_system_prompt,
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


def run(state: FraudState) -> NarrativeDraft:
    masked_evidence = [mask_pii_dict(item.model_dump()) for item in state.evidence]
    risk_tier = state.case.risk_tier if state.case else None
    policy_id = f"fraud_narrative_{state.prompt_version}"
    policy_text = PolicyRepository().get_policy_text(policy_id)

    messages = build_narrative_messages(
        case_id=state.case_id,
        risk_tier=risk_tier,
        customer_first_name=state.case.customer_first_name if state.case else None,
        masked_evidence=masked_evidence,
        validation_errors=state.validation_errors or None,
        memory_context=state.memory_context,
        retry_count=state.retry_count,
    )

    model_name = select_narrative_model(state)
    llm = get_chat_model(model_name, temperature=0)
    context = AgentInvocationContext(
        case_id=state.case_id,
        run_id=state.run_id,
        thread_id=state.thread_id,
        prompt_version=state.prompt_version,
        retry_count=state.retry_count,
        risk_tier=risk_tier,
        policy_text=policy_text,
    )
    return invoke_structured(
        llm,
        NarrativeDraft,
        messages,
        context=context,
        middleware=narrative_middleware(),
    )
