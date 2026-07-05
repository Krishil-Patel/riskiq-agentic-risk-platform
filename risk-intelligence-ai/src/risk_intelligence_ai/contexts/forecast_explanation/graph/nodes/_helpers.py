from __future__ import annotations

from risk_intelligence_ai.contexts.forecast_explanation.domain.models import (
    ForecastActual,
    ForecastExplanationOutput,
    ForecastPoint,
    VarianceRow,
)
from risk_intelligence_ai.contexts.forecast_explanation.graph.state import ForecastState


def compute_residuals(
    forecast: list[ForecastPoint],
    actuals: list[ForecastActual],
) -> list[VarianceRow]:
    actual_by_period = {item.period: item.actual_value for item in actuals}
    rows: list[VarianceRow] = []

    for point in forecast:
        actual_value = actual_by_period.get(point.period)
        if actual_value is None:
            continue
        residual = actual_value - point.forecast_value
        pct_variance = None
        if point.forecast_value != 0:
            pct_variance = (residual / point.forecast_value) * 100.0
        rows.append(
            VarianceRow(
                period=point.period,
                forecast=point.forecast_value,
                actual=actual_value,
                residual=residual,
                pct_variance=pct_variance,
            )
        )

    return rows


def build_numeric_variance_table(state: ForecastState) -> list[VarianceRow]:
    if state.residuals:
        return list(state.residuals)
    if state.forecast and state.actuals:
        return compute_residuals(state.forecast, state.actuals)
    return []


def build_fallback_output(state: ForecastState) -> ForecastExplanationOutput:
    variance_table = build_numeric_variance_table(state)
    driver_lines = []
    for driver in state.drivers:
        driver_lines.append(
            f"{driver.driver_name} ({driver.driver_id}): attributed variance {driver.attributed_variance:.0f}"
        )

    variance_summary = "STRUCTURED NUMERIC VARIANCE TABLE (fallback mode)."
    if variance_table:
        total_residual = sum(row.residual for row in variance_table)
        variance_summary += f" Net residual across periods: {total_residual:.0f}."
        latest = variance_table[-1]
        variance_summary += (
            f" Latest period {latest.period}: forecast {latest.forecast:.0f}, "
            f"actual {latest.actual:.0f}, residual {latest.residual:.0f}."
        )

    narrative = " ".join(
        [
            f"Advisory numeric comparison for forecast run {state.forecast_run_id}.",
            *driver_lines,
        ]
    )

    from risk_intelligence_ai.contexts.forecast_explanation.domain.models import DriverSummary

    drivers = [
        DriverSummary(
            driver_id=driver.driver_id,
            driver_name=driver.driver_name,
            attributed_variance=driver.attributed_variance,
            narrative=f"Attributed variance {driver.attributed_variance:.0f} from authoritative driver data.",
        )
        for driver in state.drivers
    ]

    return ForecastExplanationOutput(
        forecast_run_id=state.forecast_run_id,
        horizon=state.horizon,
        metric=state.forecast_run.metric if state.forecast_run else "txn_count",
        unit=state.forecast_run.unit if state.forecast_run else "count",
        batch_execution_id=state.forecast_run.batch_execution_id if state.forecast_run else "",
        drivers=drivers,
        seasonality_notes=state.seasonality_notes or "Seasonality assessed from deterministic driver attributions only.",
        variance_summary=variance_summary,
        narrative=narrative,
        variance_table=variance_table,
    )
