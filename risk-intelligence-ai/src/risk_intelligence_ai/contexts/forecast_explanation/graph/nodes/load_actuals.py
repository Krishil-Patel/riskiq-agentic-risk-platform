from risk_intelligence_ai.contexts.forecast_explanation import memory as forecast_memory
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._audit import FORECAST_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._deps import get_audit_logger, get_policy_repository
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._helpers import compute_residuals
from risk_intelligence_ai.contexts.forecast_explanation.graph.state import ForecastState
from risk_intelligence_ai.contexts.forecast_explanation.tools.registry import load_actuals_context
from risk_intelligence_ai.platform.cognee.recall import attach_memory_context
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def load_actuals(state: ForecastState) -> ForecastState:
    if blocking_error(state):
        return state

    if not state.forecast:
        return state.model_copy(update={"data_error": "No forecast points loaded"})

    try:
        actuals, drivers = load_actuals_context(state.forecast_run_id)
    except Exception as exc:
        return state.model_copy(update={"data_error": f"Actuals load failed: {exc}"})

    unreconciled = [
        item.period
        for item in actuals
        if item.reconciliation_status != "reconciled"
    ]
    if unreconciled:
        return state.model_copy(
            update={
                "data_error": (
                    "Actuals not fully reconciled for periods: "
                    + ", ".join(unreconciled)
                )
            }
        )

    residuals = compute_residuals(state.forecast, actuals)

    get_audit_logger().log(
        FORECAST_AUDIT_CASE_ID,
        "load_actuals",
        payload={
            "run_id": state.run_id,
            "forecast_run_id": state.forecast_run_id,
            "actual_count": len(actuals),
            "driver_count": len(drivers),
            "residual_count": len(residuals),
        },
    )

    updated = state.model_copy(
        update={
            "actuals": actuals,
            "drivers": drivers,
            "residuals": residuals,
            "reference_guidance": get_policy_repository().get_policy_text("forecast_explanation_v1"),
        }
    )

    if not forecast_memory.enabled() or state.forecast_run is None:
        return updated

    return attach_memory_context(
        state,
        updated=updated,
        recall_fn=lambda: forecast_memory.recall_prior_explanations(
            forecast_run_id=state.forecast_run_id,
            forecast_run=state.forecast_run,
        ),
        audit_event="forecast_memory_recalled",
        warning_prefix="Cognee recall skipped",
        get_audit_logger=get_audit_logger,
        audit_case_id=FORECAST_AUDIT_CASE_ID,
    )
