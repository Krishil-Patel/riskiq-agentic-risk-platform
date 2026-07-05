from typing import Literal

from pydantic import BaseModel, Field, field_validator

from risk_intelligence_ai.contexts.fraud_investigation.domain.models import (
    CaseAnomaly,
    CaseTransaction,
)

LikelyCauseClass = Literal[
    "possible_fraud",
    "data_quality_issue",
    "operational_error",
    "valid_unusual_behavior",
    "insufficient_evidence",
    "mixed_signals",
]

ConfidenceQualitative = Literal["low", "medium", "high"]

EvidenceType = Literal[
    "baseline_comparison",
    "peer_comparison",
    "anomaly_dimension",
    "history",
]

EvidenceSource = Literal["anomaly", "baseline", "peer", "history", "feature"]

FrequencyDeviation = Literal["low", "medium", "high"]

ReviewStatus = Literal["pending_analyst_review", "approved", "rejected", "not_required"]

DEFAULT_LIMITATIONS = (
    "This is an advisory explanation.",
    "No final fraud determination is made.",
)


class AnomalyCase(BaseModel):
    case_id: str
    entity_id: str
    batch_execution_id: str
    anomaly_score: float = Field(ge=0.0, le=1.0)
    baseline_txn_amount_daily_mean: float | None = None
    baseline_txn_amount_daily_std: float | None = Field(default=None, ge=0.0)
    baseline_txn_count_daily_mean: float | None = None
    baseline_txn_count_daily_std: float | None = Field(default=None, ge=0.0)
    peer_segment: str | None = None
    peer_median_daily: float | None = None
    peer_p95_daily: float | None = None
    customer_first_name: str | None = None
    customer_last_name: str | None = None
    customer_email: str | None = None
    anomaly: CaseAnomaly | None = None
    customer_history: list[CaseTransaction] = Field(default_factory=list)


class EvidenceItem(BaseModel):
    id: str
    source: EvidenceSource
    kind: str
    payload: object


class BaselineComparison(BaseModel):
    customer_prior_avg_daily_payments: float | None = None
    current_daily_payments: float | None = None
    peer_p95_daily_payments: float | None = None
    peer_median_daily_payments: float | None = None
    frequency_deviation: FrequencyDeviation | None = None
    amount_vs_baseline: str | None = None
    peer_comparison: str | None = None


class AnomalyEvidenceItem(BaseModel):
    evidence_type: EvidenceType
    feature: str
    observation: str
    citation: str

    @field_validator("feature", "observation", "citation", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        if not isinstance(v, str):
            raise TypeError("must be a string")
        stripped = v.strip()
        if not stripped:
            raise ValueError("must not be empty")
        return stripped


class AnomalyExplanationDraft(BaseModel):
    explanation: str
    likely_cause_class: LikelyCauseClass
    confidence_qualitative: ConfidenceQualitative
    evidence: list[AnomalyEvidenceItem]

    @field_validator("explanation", mode="before")
    @classmethod
    def strip_explanation(cls, v: object) -> str:
        if not isinstance(v, str):
            raise TypeError("explanation must be a string")
        stripped = v.strip()
        if not stripped:
            raise ValueError("explanation must not be empty")
        return stripped


class AnomalyAnalysisOutput(AnomalyExplanationDraft):
    non_authoritative: bool = True
    review_status: ReviewStatus = "pending_analyst_review"
    limitations: list[str] = Field(default_factory=lambda: list(DEFAULT_LIMITATIONS))
