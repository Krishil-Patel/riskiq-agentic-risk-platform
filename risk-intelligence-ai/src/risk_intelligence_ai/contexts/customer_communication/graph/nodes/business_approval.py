from langgraph.types import interrupt

from risk_intelligence_ai.contexts.customer_communication.domain.models import BusinessReviewStatus
from risk_intelligence_ai.contexts.customer_communication.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.customer_communication.graph.state import CustomerCommState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def _review_status_from_decision(decision: object) -> BusinessReviewStatus:
    if not isinstance(decision, str):
        return "rejected"
    normalized = decision.strip().lower()
    if normalized in {"approve", "approved"}:
        return "approved"
    if normalized in {"revise", "revision", "request_changes"}:
        return "revise"
    return "rejected"


def business_approval(state: CustomerCommState) -> CustomerCommState:
    if blocking_error(state):
        return state

    payload = interrupt(
        {
            "case_id": state.case_id,
            "template_id": state.template_id,
            "channel": state.channel,
            "language": state.language,
            "draft_body": state.draft_body,
            "subject": state.subject,
            "placeholders_filled": state.placeholders_filled,
            "output": state.output.model_dump() if state.output else None,
        }
    )

    decision = payload.get("decision", "reject") if isinstance(payload, dict) else "reject"
    feedback = payload.get("feedback") if isinstance(payload, dict) else None
    approver_id = payload.get("approver_id") if isinstance(payload, dict) else None
    review_status = _review_status_from_decision(decision)

    get_audit_logger().log(
        state.case_id,
        "customer_comm_business_approval",
        actor_type="analyst",
        payload={
            "run_id": state.run_id,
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
