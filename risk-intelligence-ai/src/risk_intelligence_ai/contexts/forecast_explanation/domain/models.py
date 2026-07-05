from typing import Literal

from pydantic import BaseModel, Field, field_validator

Horizon = Literal["daily", "monthly"]
ReconciliationStatus = Literal["reconciled", "partial", "pending"]
ForecastRunStatus = Literal["produced", "reconciled", "archived"]

DEFAULT_LIMITATIONS = (
    "This is an advisory forecast explanation.",
    "Figures are authoritative; the LLM did not re-forecast.",
)


class ForecastPoint(BaseModel):
    period: str
    forecast_value: float


class ForecastActual(BaseModel):
    period: str
    actual_value: float
    reconciliation_status: ReconciliationStatus = "pending"
    reconciled_at: str | None = None


class DriverAttribution(BaseModel):
    driver_id: str
    driver_name: str
    attributed_variance: float
    attribution_pct: float | None = None
    rank: int = Field(ge=1)

    @field_validator("driver_id", "driver_name", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        if not isinstance(v, str):
            raise TypeError("must be a string")
        stripped = v.strip()
        if not stripped:
            raise ValueError("must not be empty")
        return stripped


class ForecastRun(BaseModel):
    forecast_run_id: str
    batch_execution_id: str
    horizon: Horizon
    metric: str
    unit: str
    produced_at: str
    status: ForecastRunStatus = "produced"


class VarianceRow(BaseModel):
    period: str
    forecast: float
    actual: float
    residual: float
    pct_variance: float | None = None


class DriverSummary(BaseModel):
    driver_id: str
    driver_name: str
    attributed_variance: float
    narrative: str

    @field_validator("driver_id", "driver_name", "narrative", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        if not isinstance(v, str):
            raise TypeError("must be a string")
        stripped = v.strip()
        if not stripped:
            raise ValueError("must not be empty")
        return stripped


class ForecastExplanationDraft(BaseModel):
    drivers: list[DriverSummary]
    seasonality_notes: str
    variance_summary: str
    narrative: str

    @field_validator("seasonality_notes", "variance_summary", "narrative", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        if not isinstance(v, str):
            raise TypeError("must be a string")
        stripped = v.strip()
        if not stripped:
            raise ValueError("must not be empty")
        return stripped


class ForecastExplanationOutput(ForecastExplanationDraft):
    forecast_run_id: str
    horizon: Horizon
    metric: str
    unit: str
    batch_execution_id: str
    variance_table: list[VarianceRow] = Field(default_factory=list)
    non_authoritative: bool = True
    limitations: list[str] = Field(default_factory=lambda: list(DEFAULT_LIMITATIONS))
