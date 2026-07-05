from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

ModelReviewStatus = Literal["pending_model_risk_review", "approved", "rejected", "revise"]
ValidationRecommendation = Literal["approve", "reject", "conditional", "insufficient_data"]


def _strip_required(v: object) -> str:
    if not isinstance(v, str):
        raise TypeError("must be a string")
    stripped = v.strip()
    if not stripped:
        raise ValueError("must not be empty")
    return stripped


class ModelEvaluation(BaseModel):
    model_version: str
    experiment_id: str
    metric_set: str
    metrics: dict[str, float] = Field(default_factory=dict)
    metric_sets: dict[str, dict[str, float]] = Field(default_factory=dict)
    evaluated_at: str

    @field_validator("model_version", "experiment_id", "metric_set", "evaluated_at", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        return _strip_required(v)


class ModelExperiment(BaseModel):
    experiment_id: str
    model_version: str
    feature_set: str
    training_data_ref: str
    status: str

    @field_validator("experiment_id", "model_version", "feature_set", "training_data_ref", "status", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        return _strip_required(v)


class ModelThresholds(BaseModel):
    model_name: str
    thresholds: dict[str, float] = Field(default_factory=dict)
    approved_by: str
    approved_at: str

    @field_validator("model_name", "approved_by", "approved_at", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        return _strip_required(v)


class ModelValidationDraft(BaseModel):
    evidence_pack: str
    recommendation: ValidationRecommendation

    @field_validator("evidence_pack", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        return _strip_required(v)


class ModelValidationOutput(BaseModel):
    passed_controls: list[str] = Field(default_factory=list)
    failed_controls: list[str] = Field(default_factory=list)
    evidence_pack: str
    recommendation: ValidationRecommendation
    non_authoritative: bool = True
    review_status: ModelReviewStatus = "pending_model_risk_review"
    limitations: list[str] = Field(
        default_factory=lambda: [
            "Advisory validation evidence. Model-risk and business approval required for promotion."
        ]
    )

    @field_validator("evidence_pack", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        return _strip_required(v)
