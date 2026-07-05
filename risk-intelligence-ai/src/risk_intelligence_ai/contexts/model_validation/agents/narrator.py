from __future__ import annotations

import os

from risk_intelligence_ai.contexts.model_validation.domain.models import ModelValidationDraft
from risk_intelligence_ai.contexts.model_validation.graph.nodes._audit import MODEL_VALIDATION_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.model_validation.graph.nodes._deps import get_policy_repository
from risk_intelligence_ai.contexts.model_validation.graph.state import ModelValidationState
from risk_intelligence_ai.contexts.model_validation.prompts.evidence import build_evidence_messages
from risk_intelligence_ai.platform.llm.factory import get_chat_model
from risk_intelligence_ai.platform.llm.invoke import (
    AgentInvocationContext,
    audit_llm_call_complete,
    audit_llm_call_start,
    invoke_structured,
)


def run(state: ModelValidationState) -> ModelValidationDraft:
    policy_id = f"model_validation_{state.prompt_version}"
    policy_text = get_policy_repository().get_policy_text(policy_id)
    llm = get_chat_model(state.model_name or os.environ["DEFAULT_MODEL_NAME"], temperature=0)
    return invoke_structured(
        llm,
        ModelValidationDraft,
        build_evidence_messages(state),
        context=AgentInvocationContext(
            case_id=MODEL_VALIDATION_AUDIT_CASE_ID,
            run_id=state.run_id,
            thread_id=state.thread_id,
            prompt_version=state.prompt_version,
            retry_count=state.retry_count,
            policy_text=policy_text,
        ),
        middleware=[audit_llm_call_start, audit_llm_call_complete],
    )
