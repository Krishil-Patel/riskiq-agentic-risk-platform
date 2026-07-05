from __future__ import annotations

from langgraph.types import interrupt

from risk_intelligence_ai.contexts.batch_control.domain.models import BatchIncidentReviewStatus
from risk_intelligence_ai.contexts.batch_control.graph.nodes._audit import BATCH_CONTROL_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.batch_control.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.batch_control.graph.state import BatchControlState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def _review_status_from_decision(decision: object) -> BatchIncidentReviewStatus:
    if not isinstance(decision, str):
        return "rejected"
    normalized = decision.strip().lower()
    if normalized in {"approve", "approved"}:
        return "approved"
    if normalized in {"revise", "revision", "request_changes"}:
        return "revise"
    return "rejected"


def ops_review(state: BatchControlState) -> BatchControlState:
    if blocking_error(state):
        return state

    payload = interrupt(
        {
            "execution_id": state.execution_id,
            "pipeline_name": state.batch_execution.pipeline_name if state.batch_execution else None,
            "summary": state.output.summary if state.output else None,
            "output": state.output.model_dump() if state.output else None,
        }
    )

    decision = payload.get("decision", "reject") if isinstance(payload, dict) else "reject"
    feedback = payload.get("feedback") if isinstance(payload, dict) else None
    approver_id = payload.get("approver_id") if isinstance(payload, dict) else None
    review_status = _review_status_from_decision(decision)

    get_audit_logger().log(
        BATCH_CONTROL_AUDIT_CASE_ID,
        "batch_control_ops_review",
        actor_type="analyst",
        payload={
            "run_id": state.run_id,
            "execution_id": state.execution_id,
            "review_status": review_status,
            "approver_id": approver_id,
            "feedback": feedback,
        },
    )

    output = state.output
    if output is not None:
        output = output.model_copy(update={"review_status": review_status})

    return state.model_copy(
        update={
            "review_status": review_status,
            "approver_id": approver_id if isinstance(approver_id, str) else None,
            "human_feedback": feedback if isinstance(feedback, str) else None,
            "output": output,
        }
    )
