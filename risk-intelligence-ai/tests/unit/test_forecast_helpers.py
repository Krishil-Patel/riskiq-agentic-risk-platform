from risk_intelligence_ai.contexts.forecast_explanation.domain.models import (
    DriverAttribution,
    ForecastActual,
    ForecastPoint,
    ForecastRun,
)
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._helpers import (
    build_fallback_output,
    compute_residuals,
)
from risk_intelligence_ai.contexts.forecast_explanation.graph.state import ForecastState


def test_compute_residuals_aligns_periods():
    forecast = [
        ForecastPoint(period="2025-06-18", forecast_value=12400),
    ]
    actuals = [
        ForecastActual(
            period="2025-06-18",
            actual_value=9840,
            reconciliation_status="reconciled",
            reconciled_at="2025-06-19T01:00:00Z",
        )
    ]

    rows = compute_residuals(forecast, actuals)

    assert len(rows) == 1
    assert rows[0].residual == -2560
    assert rows[0].pct_variance is not None


def test_build_fallback_output_uses_authoritative_drivers():
    state = ForecastState(
        forecast_run_id="forecast_run_daily_002",
        horizon="daily",
        forecast_run=ForecastRun(
            forecast_run_id="forecast_run_daily_002",
            batch_execution_id="batch_2025-06-18",
            horizon="daily",
            metric="txn_count",
            unit="count",
            produced_at="2025-06-18T06:00:00Z",
            status="reconciled",
        ),
        forecast=[ForecastPoint(period="2025-06-18", forecast_value=12400)],
        actuals=[
            ForecastActual(
                period="2025-06-18",
                actual_value=9840,
                reconciliation_status="reconciled",
            )
        ],
        drivers=[
            DriverAttribution(
                driver_id="drv_web_channel",
                driver_name="web_channel_surge",
                attributed_variance=-1800,
                rank=1,
            )
        ],
        residuals=compute_residuals(
            [ForecastPoint(period="2025-06-18", forecast_value=12400)],
            [
                ForecastActual(
                    period="2025-06-18",
                    actual_value=9840,
                    reconciliation_status="reconciled",
                )
            ],
        ),
    )

    output = build_fallback_output(state)

    assert output.non_authoritative is True
    assert output.drivers[0].driver_id == "drv_web_channel"
    assert "fallback" in output.variance_summary.lower()
    assert output.variance_table
