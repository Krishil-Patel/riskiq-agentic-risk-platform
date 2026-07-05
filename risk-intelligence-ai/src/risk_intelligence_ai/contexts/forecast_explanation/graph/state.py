from pydantic import Field

from risk_intelligence_ai.contexts.forecast_explanation.domain.models import (
    DriverAttribution,
    DriverSummary,
    ForecastActual,
    ForecastExplanationOutput,
    ForecastPoint,
    ForecastRun,
    Horizon,
    VarianceRow,
)
from risk_intelligence_ai.shared.kernel.diagnostics import AgentDiagnostics


class ForecastState(AgentDiagnostics):
    forecast_run_id: str
    horizon: Horizon
    thread_id: str | None = None
    forecast_run: ForecastRun | None = None
    forecast: list[ForecastPoint] = Field(default_factory=list)
    actuals: list[ForecastActual] = Field(default_factory=list)
    drivers: list[DriverAttribution] = Field(default_factory=list)
    driver_summaries: list[DriverSummary] = Field(default_factory=list)
    residuals: list[VarianceRow] = Field(default_factory=list)
    seasonality_notes: str | None = None
    variance_summary: str | None = None
    narrative: str | None = None
    reference_guidance: str | None = None
    output: ForecastExplanationOutput | None = None
    memory_context: str | None = None
