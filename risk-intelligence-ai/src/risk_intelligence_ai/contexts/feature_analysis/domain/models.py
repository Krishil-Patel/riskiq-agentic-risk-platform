from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

FeatureSeverity = Literal["none", "low", "medium", "high"]
FeatureReviewStatus = Literal["pending_ml_review", "approved", "rejected", "revise"]


def _strip_required(v: object) -> str:
    if not isinstance(v, str):
        raise TypeError("must be a string")
    stripped = v.strip()
    if not stripped:
        raise ValueError("must not be empty")
    return stripped


class FeatureDefinition(BaseModel):
    feature_name: str
    description: str
    data_type: str
    source_table: str | None = None

    @field_validator("feature_name", "description", "data_type", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        return _strip_required(v)


class FeatureValueStats(BaseModel):
    feature_name: str
    mean: float | None = None
    std: float | None = None
    null_rate: float
    cardinality: int
    min_value: float | None = None
    max_value: float | None = None
    sample_count: int

    @field_validator("feature_name", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        return _strip_required(v)


class FeatureDriftResult(BaseModel):
    feature_name: str
    psi: float | None = None
    null_rate_delta: float | None = None
    cardinality_delta: int | None = None
    drifted: bool
    severity: FeatureSeverity

    @field_validator("feature_name", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        return _strip_required(v)


class FeatureAnalysisDraft(BaseModel):
    candidate_features: list[str] = Field(default_factory=list)
    documentation_md: str

    @field_validator("documentation_md", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        return _strip_required(v)


class FeatureAnalysisOutput(BaseModel):
    drifting_features: list[FeatureDriftResult] = Field(default_factory=list)
    data_quality_flags: list[str] = Field(default_factory=list)
    candidate_features: list[str] = Field(default_factory=list)
    documentation_md: str
    non_authoritative: bool = True
    review_status: FeatureReviewStatus = "pending_ml_review"

    @field_validator("documentation_md", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        return _strip_required(v)
