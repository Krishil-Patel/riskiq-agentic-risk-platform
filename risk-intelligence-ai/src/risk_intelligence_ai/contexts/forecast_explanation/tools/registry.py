from __future__ import annotations

from typing import TYPE_CHECKING

from risk_intelligence_ai.contexts.forecast_explanation.domain.models import (
    DriverAttribution,
    ForecastActual,
    ForecastPoint,
    ForecastRun,
)
from risk_intelligence_ai.contexts.forecast_explanation.tools import actuals as actuals_tools
from risk_intelligence_ai.contexts.forecast_explanation.tools import forecast as forecast_tools

if TYPE_CHECKING:
    pass


def load_forecast_context(
    forecast_run_id: str,
    *,
    horizon: str,
) -> tuple[ForecastRun, list[ForecastPoint]]:
    return forecast_tools.get_forecast(forecast_run_id, horizon=horizon)


def load_actuals_context(forecast_run_id: str) -> tuple[list[ForecastActual], list[DriverAttribution]]:
    return actuals_tools.get_actuals(forecast_run_id), actuals_tools.get_drivers(forecast_run_id)
