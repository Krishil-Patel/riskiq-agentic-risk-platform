from __future__ import annotations

from risk_intelligence_ai.contexts.forecast_explanation.domain.models import (
    DriverAttribution,
    ForecastActual,
)
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._audit import FORECAST_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._deps import (
    get_audit_logger,
    get_forecast_repository,
)
from risk_intelligence_ai.shared.security.tool_allowlist import is_forecast_tool_allowed


def get_actuals(forecast_run_id: str) -> list[ForecastActual]:
    if not is_forecast_tool_allowed("get_actuals"):
        raise PermissionError("get_actuals is not allowlisted")

    actuals = get_forecast_repository().get_actuals(forecast_run_id)
    if not actuals:
        raise ValueError(f"No actuals for run: {forecast_run_id}")

    get_audit_logger().log(
        FORECAST_AUDIT_CASE_ID,
        "forecast_tool",
        payload={
            "tool": "get_actuals",
            "forecast_run_id": forecast_run_id,
            "actual_count": len(actuals),
        },
    )
    return actuals


def get_drivers(forecast_run_id: str) -> list[DriverAttribution]:
    if not is_forecast_tool_allowed("get_drivers"):
        raise PermissionError("get_drivers is not allowlisted")

    drivers = get_forecast_repository().get_drivers(forecast_run_id)

    get_audit_logger().log(
        FORECAST_AUDIT_CASE_ID,
        "forecast_tool",
        payload={
            "tool": "get_drivers",
            "forecast_run_id": forecast_run_id,
            "driver_count": len(drivers),
        },
    )
    return drivers
