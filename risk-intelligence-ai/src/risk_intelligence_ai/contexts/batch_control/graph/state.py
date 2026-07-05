from __future__ import annotations

from pydantic import Field

from risk_intelligence_ai.contexts.batch_control.domain.models import (
    BatchExecution,
    BatchIncidentDraft,
    BatchIncidentOutput,
    BatchIncidentReviewStatus,
    DQRuleResult,
)
from risk_intelligence_ai.shared.kernel.diagnostics import AgentDiagnostics


class BatchControlState(AgentDiagnostics):
    execution_id: str
    thread_id: str | None = None
    batch_execution: BatchExecution | None = None
    failed_rules: list[DQRuleResult] = Field(default_factory=list)
    affected_counts: dict[str, int] = Field(default_factory=dict)
    total_failed_records: int = 0
    critical_rule_count: int = 0
    probable_root_cause_hint: str | None = None
    reference_guidance: str | None = None
    incident_draft: BatchIncidentDraft | None = None
    output: BatchIncidentOutput | None = None
    review_status: BatchIncidentReviewStatus | None = None
    approver_id: str | None = None
    human_feedback: str | None = None
