from __future__ import annotations

from risk_intelligence_ai.contexts.feature_analysis.graph.nodes._audit import FEATURE_ANALYSIS_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.feature_analysis.graph.state import FeatureAnalysisState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error
from risk_intelligence_ai.shared.kernel.validation_retry import apply_validation_retry
from risk_intelligence_ai.shared.policies.no_determination import check_banned_phrases


def validate_output(state: FeatureAnalysisState) -> FeatureAnalysisState:
    if blocking_error(state):
        return state
    if state.use_fallback:
        return state.model_copy(update={"validation_status": "fallback"})
    if not state.output:
        return state.model_copy(
            update={
                "validation_status": "invalid",
                "validation_errors": [*state.validation_errors, "No output to validate"],
            }
        )

    errors: list[str] = []
    output = state.output

    if sorted(output.candidate_features) != sorted(state.candidate_features):
        errors.append("Output candidate_features do not match deterministic baseline comparison")
    if len(output.drifting_features) != len(state.drift_metrics):
        errors.append("Output drifting_features length does not match deterministic drift metrics")
    unknown_features = set(output.candidate_features) - {definition.feature_name for definition in state.feature_definitions}
    if unknown_features:
        errors.append(f"Output references unknown features: {sorted(unknown_features)}")

    banned = check_banned_phrases(output.documentation_md, *output.data_quality_flags)
    if banned:
        errors.append(f"Banned phrases present: {banned}")

    if errors:
        return apply_validation_retry(
            state,
            errors=errors,
            exhausted_warning="Validation retries exhausted; using numeric drift fallback",
            invalid_warning="Feature analysis validation failed; retrying documentation draft",
        )

    get_audit_logger().log(
        FEATURE_ANALYSIS_AUDIT_CASE_ID,
        "feature_analysis_validate_output",
        payload={"run_id": state.run_id, "feature_set": state.feature_set, "status": "valid"},
    )
    return state.model_copy(update={"validation_status": "valid"})
