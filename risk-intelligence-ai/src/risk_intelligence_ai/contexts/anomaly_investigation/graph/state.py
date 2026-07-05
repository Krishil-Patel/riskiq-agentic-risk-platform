from pydantic import Field

from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import (
    AnomalyAnalysisOutput,
    AnomalyCase,
    AnomalyEvidenceItem,
    BaselineComparison,
    ConfidenceQualitative,
    EvidenceItem,
    LikelyCauseClass,
    ReviewStatus,
)
from risk_intelligence_ai.shared.kernel.diagnostics import AgentDiagnostics


class AnomalyState(AgentDiagnostics):
    case_id: str
    thread_id: str | None = None
    case: AnomalyCase | None = None
    evidence: list[EvidenceItem] = Field(default_factory=list)
    baseline_comparison: BaselineComparison | None = None
    explanation: str | None = None
    likely_cause_class: LikelyCauseClass | None = None
    confidence_qualitative: ConfidenceQualitative | None = None
    evidence_items: list[AnomalyEvidenceItem] = Field(default_factory=list)
    output: AnomalyAnalysisOutput | None = None
    review_status: ReviewStatus | None = None
    memory_context: str | None = None
