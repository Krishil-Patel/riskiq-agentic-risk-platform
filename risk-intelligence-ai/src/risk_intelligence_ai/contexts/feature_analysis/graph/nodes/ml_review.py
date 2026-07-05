from __future__ import annotations

from langgraph.types import interrupt

from risk_intelligence_ai.contexts.feature_analysis.domain.models import FeatureReviewStatus
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes._audit import FEATURE_ANALYSIS_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.feature_analysis.graph.state import FeatureAnalysisState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def _review_status_from_decision(decision: object) -> FeatureReviewStatus:
    if not isinstance(decision, str):
        return "rejected"
    normalized = decision.strip().lower()
    if normalized in {"approve", "approved"}:
        return "approved"
    if normalized in {"revise", "revision", "request_changes"}:
        return "revise"
    return "rejected"


def ml_review(state: FeatureAnalysisState) -> FeatureAnalysisState:
    if blocking_error(state):
        return state
    payload = interrupt(
        {
            "feature_set": state.feature_set,
            "publication_id": state.publication_id,
            "candidate_features": state.output.candidate_features if state.output else [],
            "output": state.output.model_dump() if state.output else None,
        }
    )
    decision = payload.get("decision", "reject") if isinstance(payload, dict) else "reject"
    feedback = payload.get("feedback") if isinstance(payload, dict) else None
    approver_id = payload.get("approver_id") if isinstance(payload, dict) else None
    review_status = _review_status_from_decision(decision)

    get_audit_logger().log(
        FEATURE_ANALYSIS_AUDIT_CASE_ID,
        "feature_analysis_ml_review",
        actor_type="analyst",
        payload={
            "run_id": state.run_id,
            "feature_set": state.feature_set,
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
