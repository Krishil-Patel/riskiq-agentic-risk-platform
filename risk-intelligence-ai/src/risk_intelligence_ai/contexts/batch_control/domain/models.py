from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

BatchExecutionStatus = Literal["succeeded", "failed", "held"]
DQRuleStatus = Literal["passed", "failed", "warn"]
DQSeverity = Literal["low", "medium", "high", "critical"]
BatchIncidentReviewStatus = Literal["pending_ops_review", "approved", "rejected", "revise"]

DEFAULT_LIMITATIONS = (
    "This is an advisory incident draft.",
    "Metrics and rule results are authoritative; the LLM did not recompute them.",
    "Requires ops approval before remediation or release actions.",
)


def _strip_required(v: object) -> str:
    if not isinstance(v, str):
        raise TypeError("must be a string")
    stripped = v.strip()
    if not stripped:
        raise ValueError("must not be empty")
    return stripped


class DQRuleResult(BaseModel):
    execution_id: str
    rule_id: str
    rule_name: str
    status: DQRuleStatus
    severity: DQSeverity
    dataset_name: str
    failed_records: int = 0
    threshold_value: float | None = None
    observed_value: float | None = None
    message: str | None = None

    @field_validator("execution_id", "rule_id", "rule_name", "dataset_name", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        return _strip_required(v)


class BatchExecution(BaseModel):
    execution_id: str
    pipeline_name: str
    status: BatchExecutionStatus
    trigger_type: str
    started_at: str
    finished_at: str | None = None
    failed_stage: str | None = None
    records_processed: int = 0
    records_failed: int = 0
    hold_reason: str | None = None

    @field_validator("execution_id", "pipeline_name", "trigger_type", "started_at", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        return _strip_required(v)


class DatasetImpact(BaseModel):
    dataset_name: str
    affected_records: int
    failed_rule_ids: list[str] = Field(default_factory=list)

    @field_validator("dataset_name", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        return _strip_required(v)


class BatchIncidentDraft(BaseModel):
    summary: str
    probable_root_cause: str
    recommended_actions: list[str] = Field(default_factory=list)
    affected_datasets: list[DatasetImpact] = Field(default_factory=list)
    failed_rule_ids: list[str] = Field(default_factory=list)

    @field_validator("summary", "probable_root_cause", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        return _strip_required(v)


class BatchIncidentOutput(BaseModel):
    execution_id: str
    pipeline_name: str
    batch_status: BatchExecutionStatus
    summary: str
    probable_root_cause: str
    recommended_actions: list[str] = Field(default_factory=list)
    affected_datasets: list[DatasetImpact] = Field(default_factory=list)
    failed_rule_ids: list[str] = Field(default_factory=list)
    total_failed_records: int = 0
    non_authoritative: bool = True
    review_status: BatchIncidentReviewStatus = "pending_ops_review"
    limitations: list[str] = Field(default_factory=lambda: list(DEFAULT_LIMITATIONS))

    @field_validator("execution_id", "pipeline_name", "summary", "probable_root_cause", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        return _strip_required(v)
