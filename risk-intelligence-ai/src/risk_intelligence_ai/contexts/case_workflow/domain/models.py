from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from risk_intelligence_ai.contexts.fraud_investigation.domain.models import CaseStatus, RiskTier

EvidenceStatus = Literal["complete", "partial", "missing"]
AdjudicationStatus = Literal["pending_analyst_review", "approved", "rejected", "inconclusive"]
AdjudicationOutcome = Literal["approve", "reject", "inconclusive"]
EscalationSeverity = Literal["low", "medium", "high", "critical"]


class WorkflowCase(BaseModel):
    case_id: str
    entity_id: str
    risk_tier: RiskTier
    batch_execution_id: str
    case_status: CaseStatus = "open"
    sla_due_at: str
    sla_tier: RiskTier
    evidence_status: EvidenceStatus
    assigned_queue: str | None = None
    fraud_score: float = Field(ge=0.0, le=1.0)
    anomaly_score: float = Field(ge=0.0, le=1.0)
    customer_first_name: str | None = None
    customer_last_name: str | None = None
    customer_email: str | None = None

    @field_validator("sla_due_at")
    @classmethod
    def validate_sla_due_at(cls, v: str) -> str:
        try:
            datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("sla_due_at must be an ISO-8601 datetime string") from exc
        return v


class SlaSnapshot(BaseModel):
    due_at: str
    tier: RiskTier
    overdue: bool
    hours_remaining: float | None = None


class RoutingDecision(BaseModel):
    assigned_queue: str
    effective_tier: RiskTier
    sla_tier: RiskTier
    rule_id: str
    rationale: str


class MissingEvidenceItem(BaseModel):
    evidence_type: str
    reason: str
    requested: bool = False


class Escalation(BaseModel):
    reason: str
    severity: EscalationSeverity
    message: str | None = None


class StatusUpdate(BaseModel):
    field: str
    old_value: str | None
    new_value: str
    updated_by: str


class CoordinationSummaryDraft(BaseModel):
    summary: str
    memory_influence_note: str | None = None

    @field_validator("summary", mode="before")
    @classmethod
    def strip_summary(cls, v: object) -> str:
        if not isinstance(v, str):
            raise TypeError("summary must be a string")
        stripped = v.strip()
        if not stripped:
            raise ValueError("summary must not be empty")
        return stripped

    @field_validator("memory_influence_note", mode="before")
    @classmethod
    def strip_memory_note(cls, v: object) -> str | None:
        if v is None:
            return None
        if not isinstance(v, str):
            raise TypeError("memory_influence_note must be a string")
        stripped = v.strip()
        return stripped or None


class FraudCaseWorkflowOutput(BaseModel):
    routing_decision: RoutingDecision
    missing_evidence: list[MissingEvidenceItem] = Field(default_factory=list)
    escalations: list[Escalation] = Field(default_factory=list)
    status_updates: list[StatusUpdate] = Field(default_factory=list)
    coordination_summary: str
    memory_influence_note: str | None = None
    non_authoritative: bool = True
    review_status: AdjudicationStatus = "pending_analyst_review"
