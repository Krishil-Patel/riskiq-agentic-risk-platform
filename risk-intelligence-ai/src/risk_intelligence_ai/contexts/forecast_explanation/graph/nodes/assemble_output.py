from risk_intelligence_ai.contexts.forecast_explanation.domain.models import (
    DriverSummary,
    ForecastExplanationOutput,
)
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._helpers import (
    build_fallback_output,
    build_numeric_variance_table,
)
from risk_intelligence_ai.contexts.forecast_explanation.graph.state import ForecastState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def assemble_output(state: ForecastState) -> ForecastState:
    if blocking_error(state) and not state.forecast:
        return state

    variance_table = build_numeric_variance_table(state)

    if state.use_fallback or not state.narrative:
        output = build_fallback_output(state)
        return state.model_copy(
            update={
                "seasonality_notes": output.seasonality_notes,
                "variance_summary": output.variance_summary,
                "narrative": output.narrative,
                "output": output,
            }
        )

    drivers = list(state.driver_summaries)
    if not drivers:
        for driver in state.drivers:
            drivers.append(
                DriverSummary(
                    driver_id=driver.driver_id,
                    driver_name=driver.driver_name,
                    attributed_variance=driver.attributed_variance,
                    narrative=(
                        f"Driver {driver.driver_name} contributed attributed variance "
                        f"{driver.attributed_variance:.0f}."
                    ),
                )
            )

    forecast_run = state.forecast_run
    output = ForecastExplanationOutput(
        forecast_run_id=state.forecast_run_id,
        horizon=state.horizon,
        metric=forecast_run.metric if forecast_run else "txn_count",
        unit=forecast_run.unit if forecast_run else "count",
        batch_execution_id=forecast_run.batch_execution_id if forecast_run else "",
        drivers=drivers,
        seasonality_notes=state.seasonality_notes or "",
        variance_summary=state.variance_summary or "",
        narrative=state.narrative or "",
        variance_table=variance_table,
    )

    return state.model_copy(update={"output": output})
