from langgraph.types import interrupt

from risk_intelligence_ai.contexts.reporting.domain.models import ReportingReviewStatus
from risk_intelligence_ai.contexts.reporting.graph.nodes._audit import REPORTING_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.reporting.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.reporting.graph.state import ReportingState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def _review_status_from_decision(decision: object) -> ReportingReviewStatus:
    if not isinstance(decision, str):
        return "rejected"
    normalized = decision.strip().lower()
    if normalized in {"approve", "approved"}:
        return "approved"
    if normalized in {"revise", "revision", "request_changes"}:
        return "revise"
    return "rejected"


def reporting_review(state: ReportingState) -> ReportingState:
    if blocking_error(state):
        return state

    payload = interrupt(
        {
            "report_id": state.report_id,
            "period": state.period,
            "narrative": state.output.narrative if state.output else None,
            "key_movements": [item.model_dump() for item in state.output.key_movements] if state.output else [],
            "cited_datasets": state.cited_datasets,
            "output": state.output.model_dump() if state.output else None,
        }
    )

    decision = payload.get("decision", "reject") if isinstance(payload, dict) else "reject"
    feedback = payload.get("feedback") if isinstance(payload, dict) else None
    approver_id = payload.get("approver_id") if isinstance(payload, dict) else None
    review_status = _review_status_from_decision(decision)

    get_audit_logger().log(
        REPORTING_AUDIT_CASE_ID,
        "reporting_review",
        actor_type="analyst",
        payload={
            "run_id": state.run_id,
            "report_id": state.report_id,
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
