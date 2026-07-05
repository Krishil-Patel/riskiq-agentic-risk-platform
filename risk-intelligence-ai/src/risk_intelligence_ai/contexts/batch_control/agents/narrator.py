from __future__ import annotations

import os

from risk_intelligence_ai.contexts.batch_control.domain.models import BatchIncidentDraft
from risk_intelligence_ai.contexts.batch_control.graph.nodes._audit import BATCH_CONTROL_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.batch_control.graph.nodes._deps import get_policy_repository
from risk_intelligence_ai.contexts.batch_control.graph.state import BatchControlState
from risk_intelligence_ai.contexts.batch_control.prompts.narrative import build_narrative_messages
from risk_intelligence_ai.platform.llm.factory import get_chat_model
from risk_intelligence_ai.platform.llm.invoke import (
    AgentInvocationContext,
    audit_llm_call_complete,
    audit_llm_call_start,
    invoke_structured,
)

BATCH_CONTROL_SYSTEM_POLICY = """You draft ops incident summaries for failed batch and data-quality controls.
Use only provided execution metadata and failed rule results.
Recommend investigation or remediation steps, but do not claim remediation is complete."""


def run(state: BatchControlState) -> BatchIncidentDraft:
    policy_id = f"batch_control_{state.prompt_version}"
    policy_text = get_policy_repository().get_policy_text(policy_id)
    llm = get_chat_model(state.model_name or os.environ["DEFAULT_MODEL_NAME"], temperature=0)
    return invoke_structured(
        llm,
        BatchIncidentDraft,
        build_narrative_messages(state),
        context=AgentInvocationContext(
            case_id=BATCH_CONTROL_AUDIT_CASE_ID,
            run_id=state.run_id,
            thread_id=state.thread_id,
            prompt_version=state.prompt_version,
            retry_count=state.retry_count,
            policy_text=policy_text or BATCH_CONTROL_SYSTEM_POLICY,
        ),
        middleware=[audit_llm_call_start, audit_llm_call_complete],
    )
