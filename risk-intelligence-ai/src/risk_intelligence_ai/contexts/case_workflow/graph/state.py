from pydantic import Field

from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import AnomalyAnalysisOutput
from risk_intelligence_ai.contexts.case_workflow.domain.models import (
    AdjudicationOutcome,
    AdjudicationStatus,
    Escalation,
    EvidenceStatus,
    FraudCaseWorkflowOutput,
    MissingEvidenceItem,
    RoutingDecision,
    SlaSnapshot,
    StatusUpdate,
    WorkflowCase,
)
from risk_intelligence_ai.contexts.fraud_investigation.domain.models import FraudAnalysisOutput, RiskTier
from risk_intelligence_ai.shared.kernel.diagnostics import AgentDiagnostics


class WorkflowState(AgentDiagnostics):
    case_id: str
    thread_id: str | None = None

    case: WorkflowCase | None = None
    tier: RiskTier | None = None
    evidence_status: EvidenceStatus | None = None
    sla: SlaSnapshot | None = None

    fraud_draft: FraudAnalysisOutput | None = None
    anomaly_draft: AnomalyAnalysisOutput | None = None

    missing_evidence: list[MissingEvidenceItem] = Field(default_factory=list)
    routing_decision: RoutingDecision | None = None
    escalations: list[Escalation] = Field(default_factory=list)
    status_updates: list[StatusUpdate] = Field(default_factory=list)
    coordination_summary: str | None = None
    memory_influence_note: str | None = None
    reference_guidance: str | None = None
    output: FraudCaseWorkflowOutput | None = None

    review_status: AdjudicationStatus | None = None
    adjudication_outcome: AdjudicationOutcome | None = None
    human_feedback: str | None = None
    memory_context: str | None = None
