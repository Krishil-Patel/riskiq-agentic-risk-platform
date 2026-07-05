from datetime import datetime
from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator

RiskTier = Literal["Tier1", "Tier2", "Tier3", "Tier4"]
CaseStatus = Literal["open", "in_progress", "closed", "escalated"]
RuleSeverity = Literal["low", "medium", "high", "critical"]
TxnChannel = Literal["mobile", "web", "branch", "atm", "api"]
FactorSource = Literal["score", "shap", "rule", "history", "anomaly", "baseline"]
ReviewStatus = Literal["pending_analyst_review", "approved", "rejected", "not_required"]


class CaseAnomaly(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    alert_id: str
    feature: str
    value: float = Field(validation_alias=AliasChoices("value", "observed_value"))
    expected_range: tuple[float | None, float | None] | None = None

    @field_validator("expected_range", mode="before")
    @classmethod
    def normalize_expected_range(cls, v: object) -> tuple[float | None, float | None] | None:
        if v is None:
            return None
        if isinstance(v, (list, tuple)) and len(v) == 2:
            return (v[0], v[1])
        raise ValueError("expected_range must be a 2-item list or tuple")

    @field_validator("expected_range")
    @classmethod
    def validate_expected_range(
        cls, v: tuple[float | None, float | None] | None
    ) -> tuple[float | None, float | None] | None:
        if v is None:
            return None
        lo, hi = v
        if lo is not None and hi is not None and lo > hi:
            raise ValueError("expected_range min must be <= max")
        return v


class CaseRuleHit(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    rule_id: str
    rule_name: str = Field(validation_alias=AliasChoices("rule_name", "name"))
    severity: RuleSeverity
    description: str | None = None


class CaseTransaction(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    txn_id: str
    amount: float = Field(ge=0.0)
    channel: TxnChannel
    device_id: str
    txn_ts: str = Field(validation_alias=AliasChoices("txn_ts", "ts"))

    @field_validator("txn_ts")
    @classmethod
    def validate_txn_ts(cls, v: str) -> str:
        try:
            datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("txn_ts must be an ISO-8601 datetime string") from exc
        return v


class FraudCase(BaseModel):
    case_id: str
    entity_id: str
    risk_tier: RiskTier
    batch_execution_id: str
    case_status: CaseStatus = "open"
    fraud_score: float = Field(ge=0.0, le=1.0)
    anomaly_score: float = Field(ge=0.0, le=1.0)
    shap_velocity_24h: float | None = None
    shap_new_device: float | None = None
    shap_amount_zscore: float | None = None
    shap_geo_distance_km: float | None = None
    shap_merchant_category_mismatch: float | None = None
    baseline_txn_amount_daily_mean: float | None = None
    baseline_txn_amount_daily_std: float | None = Field(default=None, ge=0.0)
    baseline_txn_count_daily_mean: float | None = None
    baseline_txn_count_daily_std: float | None = Field(default=None, ge=0.0)
    customer_first_name: str | None = None
    customer_last_name: str | None = None
    customer_email: str | None = None
    rule_hits: list[CaseRuleHit] = Field(default_factory=list)
    customer_history: list[CaseTransaction] = Field(default_factory=list)
    anomaly: CaseAnomaly | None = None


class EvidenceItem(BaseModel):
    id: str
    source: FactorSource
    kind: str
    payload: object


class ContributingFactor(BaseModel):
    factor: str
    source: FactorSource
    citation: str

    @field_validator("factor", "citation", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        if not isinstance(v, str):
            raise TypeError("must be a string")
        stripped = v.strip()
        if not stripped:
            raise ValueError("must not be empty")
        return stripped


class FraudAnalysisOutput(BaseModel):
    summary: str
    contributing_factors: list[ContributingFactor]
    draft_narrative: str
    recommended_priority: RiskTier
    non_authoritative: bool = True
    review_status: ReviewStatus = "pending_analyst_review"


class NarrativeDraft(BaseModel):
    summary: str
    contributing_factors: list[ContributingFactor]
    draft_narrative: str
