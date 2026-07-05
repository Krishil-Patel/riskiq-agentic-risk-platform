from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._audit import FORECAST_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.forecast_explanation.graph.state import ForecastState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error
from risk_intelligence_ai.shared.kernel.validation_retry import apply_validation_retry
from risk_intelligence_ai.shared.policies.forecast_grounding import validate_forecast_output
from risk_intelligence_ai.shared.policies.no_determination import check_banned_phrases


def validate_output(state: ForecastState) -> ForecastState:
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

    banned = check_banned_phrases(
        state.narrative or "",
        state.variance_summary or "",
        state.seasonality_notes or "",
    )
    if banned:
        errors.append(f"Banned phrases present: {banned}")

    errors.extend(validate_forecast_output(state.output, attributions=state.drivers))

    if errors:
        return apply_validation_retry(
            state,
            errors=errors,
            exhausted_warning="Validation retries exhausted; using numeric variance table fallback",
            invalid_warning="Output validation failed; retrying explanation generation",
        )

    get_audit_logger().log(
        FORECAST_AUDIT_CASE_ID,
        "validate_output",
        payload={
            "run_id": state.run_id,
            "forecast_run_id": state.forecast_run_id,
            "status": "valid",
        },
    )
    return state.model_copy(update={"validation_status": "valid"})
