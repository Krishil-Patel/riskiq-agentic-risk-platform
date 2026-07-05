from typing import Literal

from pydantic import BaseModel, Field, field_validator

ReportType = Literal["forecasting"]

ReportingReviewStatus = Literal[
    "pending_reporting_review",
    "approved",
    "rejected",
    "revise",
]

MovementDirection = Literal["up", "down", "flat"]

DEFAULT_LIMITATIONS = (
    "This is an advisory management narrative draft.",
    "Figures are authoritative; the LLM did not recompute metrics.",
    "Requires reporting-owner approval before distribution.",
)


class ReportMetric(BaseModel):
    metric_id: str
    name: str
    value: float
    unit: str
    period: str
    prior_value: float | None = None

    @field_validator("metric_id", "name", "unit", "period", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        if not isinstance(v, str):
            raise TypeError("must be a string")
        stripped = v.strip()
        if not stripped:
            raise ValueError("must not be empty")
        return stripped


class KeyMovement(BaseModel):
    metric_id: str
    direction: MovementDirection
    magnitude: str
    period: str
    narrative: str

    @field_validator("metric_id", "magnitude", "period", "narrative", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        if not isinstance(v, str):
            raise TypeError("must be a string")
        stripped = v.strip()
        if not stripped:
            raise ValueError("must not be empty")
        return stripped


class ReportNarrativeDraft(BaseModel):
    narrative: str
    key_movements: list[KeyMovement] = Field(default_factory=list)

    @field_validator("narrative", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        if not isinstance(v, str):
            raise TypeError("must be a string")
        stripped = v.strip()
        if not stripped:
            raise ValueError("must not be empty")
        return stripped


class ReportNarrativeOutput(BaseModel):
    narrative: str
    key_movements: list[KeyMovement] = Field(default_factory=list)
    cited_datasets: list[str] = Field(default_factory=list)
    period: str
    report_id: str
    report_type: ReportType = "forecasting"
    non_authoritative: bool = True
    review_status: ReportingReviewStatus = "pending_reporting_review"
    limitations: list[str] = Field(default_factory=lambda: list(DEFAULT_LIMITATIONS))

    @field_validator("narrative", "period", "report_id", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        if not isinstance(v, str):
            raise TypeError("must be a string")
        stripped = v.strip()
        if not stripped:
            raise ValueError("must not be empty")
        return stripped
