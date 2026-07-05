from risk_intelligence_ai.contexts.forecast_explanation.domain.models import (
    DriverAttribution,
    DriverSummary,
    ForecastExplanationOutput,
)
from risk_intelligence_ai.shared.policies.forecast_grounding import (
    check_forecast_banned_phrases,
    validate_forecast_output,
)


def test_check_forecast_banned_phrases_detects_reforecast_language():
    banned = check_forecast_banned_phrases("We forecast volume will reach 10k next week.")
    assert "we forecast" in banned
    assert "will reach" in banned


def test_validate_forecast_output_rejects_unknown_driver_id():
    output = ForecastExplanationOutput(
        forecast_run_id="forecast_run_daily_002",
        horizon="daily",
        metric="txn_count",
        unit="count",
        batch_execution_id="batch_2025-06-18",
        drivers=[
            DriverSummary(
                driver_id="drv_unknown",
                driver_name="unknown",
                attributed_variance=-100,
                narrative="Unknown driver.",
            )
        ],
        seasonality_notes="No notable seasonality.",
        variance_summary="Variance observed.",
        narrative="Advisory explanation.",
    )
    attributions = [
        DriverAttribution(
            driver_id="drv_web_channel",
            driver_name="web_channel_surge",
            attributed_variance=-1800,
            rank=1,
        )
    ]

    errors = validate_forecast_output(output, attributions=attributions)

    assert any("Unknown driver_id" in error for error in errors)


def test_validate_forecast_output_rejects_variance_mismatch():
    output = ForecastExplanationOutput(
        forecast_run_id="forecast_run_daily_002",
        horizon="daily",
        metric="txn_count",
        unit="count",
        batch_execution_id="batch_2025-06-18",
        drivers=[
            DriverSummary(
                driver_id="drv_web_channel",
                driver_name="web_channel_surge",
                attributed_variance=-999,
                narrative="Mismatch.",
            )
        ],
        seasonality_notes="No notable seasonality.",
        variance_summary="Variance observed.",
        narrative="Advisory explanation.",
    )
    attributions = [
        DriverAttribution(
            driver_id="drv_web_channel",
            driver_name="web_channel_surge",
            attributed_variance=-1800,
            rank=1,
        )
    ]

    errors = validate_forecast_output(output, attributions=attributions)

    assert any("Variance mismatch" in error for error in errors)
