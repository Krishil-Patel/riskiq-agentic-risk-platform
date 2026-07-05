from __future__ import annotations

from risk_intelligence_ai.contexts.forecast_explanation.domain.models import (
    DriverAttribution,
    DriverSummary,
    ForecastExplanationOutput,
)

FORECAST_BANNED_PHRASES = [
    "we forecast",
    "projected to",
    "will reach",
    "expected to hit",
    "re-forecast",
    "reforecast",
]


def check_forecast_banned_phrases(*texts: str) -> list[str]:
    combined = " ".join(t or "" for t in texts).lower()
    return [phrase for phrase in FORECAST_BANNED_PHRASES if phrase in combined]


def validate_driver_ids(
    drivers: list[DriverSummary],
    attributions: list[DriverAttribution],
) -> list[str]:
    allowed = {item.driver_id for item in attributions}
    errors: list[str] = []
    for driver in drivers:
        if driver.driver_id not in allowed:
            errors.append(f"Unknown driver_id: {driver.driver_id}")
    return errors


def validate_driver_variances(
    drivers: list[DriverSummary],
    attributions: list[DriverAttribution],
    *,
    tolerance_ratio: float = 0.0001,
) -> list[str]:
    by_id = {item.driver_id: item.attributed_variance for item in attributions}
    errors: list[str] = []
    for driver in drivers:
        authoritative = by_id.get(driver.driver_id)
        if authoritative is None:
            continue
        if authoritative == 0:
            if driver.attributed_variance != 0:
                errors.append(
                    f"Variance mismatch for {driver.driver_id}: "
                    f"expected 0, got {driver.attributed_variance}"
                )
            continue
        relative_error = abs(driver.attributed_variance - authoritative) / abs(authoritative)
        if relative_error > tolerance_ratio:
            errors.append(
                f"Variance mismatch for {driver.driver_id}: "
                f"expected {authoritative}, got {driver.attributed_variance}"
            )
    return errors


def validate_forecast_output(
    output: ForecastExplanationOutput,
    *,
    attributions: list[DriverAttribution],
) -> list[str]:
    errors: list[str] = []

    banned = check_forecast_banned_phrases(
        output.narrative,
        output.variance_summary,
        output.seasonality_notes,
    )
    if banned:
        errors.append(f"Banned forecast phrases present: {banned}")

    if not output.variance_summary:
        errors.append("Missing variance_summary")
    if not output.narrative:
        errors.append("Missing narrative")
    if not output.seasonality_notes:
        errors.append("Missing seasonality_notes")

    if attributions and not output.drivers:
        errors.append("Missing driver summaries when attributions exist")

    errors.extend(validate_driver_ids(output.drivers, attributions))
    errors.extend(validate_driver_variances(output.drivers, attributions))

    return errors
