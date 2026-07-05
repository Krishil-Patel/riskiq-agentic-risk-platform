from __future__ import annotations

import os
from typing import Any, cast

from langchain.agents.middleware import PIIMiddleware, dynamic_prompt
from langchain.agents.middleware.types import AgentMiddleware, ModelRequest

import risk_intelligence_ai.app.settings  # noqa: F401 — load .env
from risk_intelligence_ai.contexts.customer_communication.domain.models import MessageDraft
from risk_intelligence_ai.contexts.customer_communication.graph.state import CustomerCommState
from risk_intelligence_ai.contexts.customer_communication.prompts.message import build_message_messages
from risk_intelligence_ai.platform.llm.factory import get_chat_model
from risk_intelligence_ai.platform.llm.invoke import (
    AgentInvocationContext,
    audit_llm_call_complete,
    audit_llm_call_start,
    invoke_structured,
)
from risk_intelligence_ai.shared.security.pii_redactor import mask_pii_dict

CUSTOMER_MESSAGE_SYSTEM_POLICY = """You are a customer communication assistant. Your job is to fill approved template placeholders for business review only. Use empathetic, non-accusatory language. Never reveal rules, thresholds, risk indicators, model logic, or other-customer data. Do not rewrite the template — return placeholder values only."""


def build_customer_message_system_prompt(ctx: AgentInvocationContext) -> str:
    parts = [
        CUSTOMER_MESSAGE_SYSTEM_POLICY,
        f"Policy version: {ctx.prompt_version}.",
    ]

    if ctx.retry_count > 0:
        parts.append(
            f"This is retry attempt {ctx.retry_count}. Correct compliance issues noted in the user message."
        )

    if ctx.policy_text:
        parts.append(f"Compliance policies:\n{ctx.policy_text}")

    return "\n".join(parts)


@dynamic_prompt
def customer_message_system_prompt(request: ModelRequest) -> str:
    ctx = request.runtime.context
    if not isinstance(ctx, AgentInvocationContext):
        return CUSTOMER_MESSAGE_SYSTEM_POLICY
    return build_customer_message_system_prompt(ctx)


def select_composer_model(state: CustomerCommState) -> str:
    base = state.model_name or os.environ["DEFAULT_MODEL_NAME"]
    upgrade = os.environ["RETRY_MODEL_NAME"] or base
    if state.retry_count > 0:
        return upgrade
    return base


def composer_middleware() -> list[AgentMiddleware[Any, AgentInvocationContext, Any]]:
    return cast(
        list[AgentMiddleware[Any, AgentInvocationContext, Any]],
        [
            audit_llm_call_start,
            audit_llm_call_complete,
            customer_message_system_prompt,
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


def run(state: CustomerCommState) -> MessageDraft:
    if state.case_summary is None or state.approved_template is None or state.comms_policy is None:
        raise ValueError("case_summary, approved_template, and comms_policy are required")

    template = state.approved_template
    messages = build_message_messages(
        case_id=state.case_id,
        channel=state.channel,
        language=state.language,
        body_template=template.body_template,
        subject_template=template.subject_template,
        allowed_placeholders=template.allowed_placeholders,
        case_summary=mask_pii_dict(state.case_summary.model_dump()),
        comms_policy=state.comms_policy,
        validation_errors=state.validation_errors or None,
        retry_count=state.retry_count,
    )

    model_name = select_composer_model(state)
    llm = get_chat_model(model_name, temperature=0)
    context = AgentInvocationContext(
        case_id=state.case_id,
        run_id=state.run_id,
        thread_id=state.thread_id,
        prompt_version=state.prompt_version,
        retry_count=state.retry_count,
        policy_text=state.comms_policy,
    )
    return invoke_structured(
        llm,
        MessageDraft,
        messages,
        context=context,
        middleware=composer_middleware(),
    )
