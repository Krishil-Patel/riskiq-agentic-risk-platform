from __future__ import annotations

import json

from langchain_core.messages import HumanMessage, SystemMessage

from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.shared.customer.profile import customer_full_name, customer_greeting_name

COORDINATOR_SYSTEM_POLICY = """You are a fraud case workflow coordinator. Your job is to produce an advisory coordination summary for analyst review only.
You must NOT adjudicate fraud outcomes or approve/decline payments.
Summarize what is ready, what evidence is missing, routing decisions, and escalations using only provided context.

Fraud and anomaly investigations have already run before you summarize. Use the fraud and anomaly draft fields in context; do not delegate to other agents.
Use `get_case` to refresh case and draft state when needed before summarizing."""


def build_coordinator_system_prompt() -> str:
    return COORDINATOR_SYSTEM_POLICY


def build_coordinator_messages(
    state: WorkflowState,
    *,
    policy_text: str = "",
) -> list[SystemMessage | HumanMessage]:
    context = {
        "case_id": state.case_id,
        "parent_thread_id": state.thread_id,
        "tier": state.tier,
        "evidence_status": state.evidence_status,
        "sla": state.sla.model_dump() if state.sla else None,
        "routing_decision": state.routing_decision.model_dump() if state.routing_decision else None,
        "missing_evidence": [item.model_dump() for item in state.missing_evidence],
        "escalations": [item.model_dump() for item in state.escalations],
        "status_updates": [item.model_dump() for item in state.status_updates],
        "fraud_draft_summary": state.fraud_draft.summary if state.fraud_draft else None,
        "anomaly_draft_explanation": state.anomaly_draft.explanation if state.anomaly_draft else None,
    }
    if state.validation_errors:
        context["validation_errors"] = state.validation_errors
    if state.human_feedback:
        context["human_feedback"] = state.human_feedback
    if state.case is not None:
        context["customer"] = {
            "greeting_name": customer_greeting_name(
                first_name=state.case.customer_first_name,
                last_name=state.case.customer_last_name,
            ),
            "full_name": customer_full_name(
                first_name=state.case.customer_first_name,
                last_name=state.case.customer_last_name,
            ),
            "email": state.case.customer_email,
        }

    human_sections = [
        "Case workflow context (advisory only):",
        json.dumps(context, indent=2, default=str),
    ]
    if state.memory_context:
        human_sections.append(
            "Prior workflow context (non-citable — advisory background only):\n"
            f"{state.memory_context.strip()}"
        )
    if state.reference_guidance:
        human_sections.append(
            "Workflow guidance (reference context):\n"
            f"{state.reference_guidance.strip()}"
        )

    parts = [
        COORDINATOR_SYSTEM_POLICY,
        "Produce a concise coordination summary (2-4 sentences) for the analyst.",
    ]
    if state.memory_context:
        parts.append(
            "If prior workflow memory is provided, set memory_influence_note to one sentence "
            "explaining how it informed your summary (routing, escalation, or evidence emphasis). "
            "Do not include the 'Memory (advisory):' prefix in that field. "
            "Do not cite memory as evidence or add prior case IDs to the main summary as "
            "authoritative facts."
        )
    if policy_text:
        parts.append(policy_text)
    if state.retry_count > 0:
        parts.append(f"Retry attempt {state.retry_count}: fix prior validation issues.")

    return [
        SystemMessage(content="\n".join(parts)),
        HumanMessage(content="\n\n".join(human_sections)),
    ]
