from langgraph.types import interrupt

from risk_intelligence_ai.contexts.case_workflow.domain.models import AdjudicationOutcome
from risk_intelligence_ai.contexts.case_workflow.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def adjudication_outcome_from_decision(decision: object) -> AdjudicationOutcome | None:
    if not isinstance(decision, str):
        return "reject"
    normalized = decision.strip().lower()
    if normalized in {"approve", "approved"}:
        return "approve"
    if normalized in {"inconclusive", "undetermined"}:
        return "inconclusive"
    return "reject"


def review_status_from_outcome(outcome: AdjudicationOutcome) -> str:
    if outcome == "approve":
        return "approved"
    if outcome == "inconclusive":
        return "inconclusive"
    return "rejected"


def human_review(state: WorkflowState) -> WorkflowState:
    if blocking_error(state):
        return state

    payload = interrupt(
        {
            "case_id": state.case_id,
            "coordination_summary": state.coordination_summary,
            "routing_decision": state.routing_decision.model_dump() if state.routing_decision else None,
            "missing_evidence": [item.model_dump() for item in state.missing_evidence],
            "escalations": [item.model_dump() for item in state.escalations],
            "output": state.output.model_dump() if state.output else None,
        }
    )

    decision = payload.get("decision", "reject") if isinstance(payload, dict) else "reject"
    feedback = payload.get("feedback") if isinstance(payload, dict) else None
    outcome = adjudication_outcome_from_decision(decision) or "reject"
    review_status = review_status_from_outcome(outcome)

    get_audit_logger().log(
        state.case_id,
        "human_review",
        actor_type="analyst",
        payload={
            "run_id": state.run_id,
            "review_status": review_status,
            "adjudication_outcome": outcome,
            "feedback": feedback,
        },
    )

    output = state.output
    if output is not None:
        output = output.model_copy(update={"review_status": review_status})

    return state.model_copy(
        update={
            "review_status": review_status,
            "adjudication_outcome": outcome,
            "human_feedback": feedback,
            "output": output,
        }
    )
