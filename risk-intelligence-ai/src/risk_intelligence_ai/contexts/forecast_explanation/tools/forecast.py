from __future__ import annotations

from risk_intelligence_ai.contexts.forecast_explanation.domain.models import ForecastPoint, ForecastRun
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._audit import FORECAST_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._deps import (
    get_audit_logger,
    get_forecast_repository,
)
from risk_intelligence_ai.shared.security.tool_allowlist import is_forecast_tool_allowed


def get_forecast(forecast_run_id: str, *, horizon: str) -> tuple[ForecastRun, list[ForecastPoint]]:
    if not is_forecast_tool_allowed("get_forecast"):
        raise PermissionError("get_forecast is not allowlisted")

    repo = get_forecast_repository()
    forecast_run = repo.get_forecast_run(forecast_run_id, horizon)  # type: ignore[arg-type]
    if forecast_run is None:
        raise ValueError(f"Forecast run not found: {forecast_run_id} ({horizon})")

    points = repo.get_forecast_points(forecast_run_id)
    if not points:
        raise ValueError(f"No forecast points for run: {forecast_run_id}")

    get_audit_logger().log(
        FORECAST_AUDIT_CASE_ID,
        "forecast_tool",
        payload={
            "tool": "get_forecast",
            "forecast_run_id": forecast_run_id,
            "horizon": horizon,
            "point_count": len(points),
        },
    )
    return forecast_run, points
