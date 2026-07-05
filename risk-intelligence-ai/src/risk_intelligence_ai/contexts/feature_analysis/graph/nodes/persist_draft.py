from __future__ import annotations

from risk_intelligence_ai.contexts.feature_analysis.graph.nodes._audit import FEATURE_ANALYSIS_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes._deps import get_audit_logger, get_feature_repository
from risk_intelligence_ai.contexts.feature_analysis.graph.state import FeatureAnalysisState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def persist_draft(state: FeatureAnalysisState) -> FeatureAnalysisState:
    if blocking_error(state):
        return state
    if state.review_status != "approved" or state.output is None:
        return state
    output = state.output.model_copy(update={"review_status": "approved"})
    try:
        get_feature_repository().save_analysis_draft(
            state.feature_set,
            state.publication_id,
            output.model_dump(),
            updated_by=state.approver_id or "feature-analysis-agent",
        )
        get_audit_logger().log(
            FEATURE_ANALYSIS_AUDIT_CASE_ID,
            "feature_analysis_draft_persisted",
            actor_type="analyst",
            payload={
                "run_id": state.run_id,
                "feature_set": state.feature_set,
                "publication_id": state.publication_id,
                "approver_id": state.approver_id,
                "review_status": output.review_status,
            },
        )
    except Exception as exc:
        return state.model_copy(update={"db_error": f"Failed to persist feature analysis draft: {exc}"})
    return state.model_copy(update={"output": output})
