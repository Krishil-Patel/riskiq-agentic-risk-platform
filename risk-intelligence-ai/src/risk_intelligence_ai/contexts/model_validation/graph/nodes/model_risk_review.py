from __future__ import annotations

from langgraph.types import interrupt

from risk_intelligence_ai.contexts.model_validation.domain.models import ModelReviewStatus
from risk_intelligence_ai.contexts.model_validation.graph.nodes._audit import MODEL_VALIDATION_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.model_validation.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.model_validation.graph.state import ModelValidationState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def _review_status_from_decision(decision: object) -> ModelReviewStatus:
    if not isinstance(decision, str):
        return "rejected"
    normalized = decision.strip().lower()
    if normalized in {"approve", "approved"}:
        return "approved"
    if normalized in {"revise", "revision", "request_changes"}:
        return "revise"
    return "rejected"


def model_risk_review(state: ModelValidationState) -> ModelValidationState:
    if blocking_error(state):
        return state
    payload = interrupt(
        {
            "model_version": state.model_version,
            "experiment_id": state.experiment_id,
            "recommendation": state.output.recommendation if state.output else None,
            "failed_controls": state.output.failed_controls if state.output else [],
            "output": state.output.model_dump() if state.output else None,
        }
    )
    decision = payload.get("decision", "reject") if isinstance(payload, dict) else "reject"
    feedback = payload.get("feedback") if isinstance(payload, dict) else None
    approver_id = payload.get("approver_id") if isinstance(payload, dict) else None
    review_status = _review_status_from_decision(decision)

    get_audit_logger().log(
        MODEL_VALIDATION_AUDIT_CASE_ID,
        "model_validation_review",
        actor_type="analyst",
        payload={
            "run_id": state.run_id,
            "model_version": state.model_version,
            "experiment_id": state.experiment_id,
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
