from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._audit import FORECAST_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.forecast_explanation.graph.state import ForecastState
from risk_intelligence_ai.contexts.forecast_explanation.tools.registry import load_forecast_context
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def load_forecast(state: ForecastState) -> ForecastState:
    if blocking_error(state):
        return state

    try:
        forecast_run, forecast_points = load_forecast_context(
            state.forecast_run_id,
            horizon=state.horizon,
        )
    except Exception as exc:
        return state.model_copy(update={"data_error": f"Forecast load failed: {exc}"})

    get_audit_logger().log(
        FORECAST_AUDIT_CASE_ID,
        "load_forecast",
        payload={
            "run_id": state.run_id,
            "forecast_run_id": state.forecast_run_id,
            "horizon": state.horizon,
            "point_count": len(forecast_points),
        },
    )

    return state.model_copy(
        update={
            "forecast_run": forecast_run,
            "forecast": forecast_points,
        }
    )
