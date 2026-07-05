from pydantic import Field

from risk_intelligence_ai.contexts.fraud_investigation.domain.models import (
    ContributingFactor,
    EvidenceItem,
    FraudAnalysisOutput,
    FraudCase,
    ReviewStatus,
    RiskTier,
)
from risk_intelligence_ai.shared.kernel.diagnostics import AgentDiagnostics


class FraudState(AgentDiagnostics):
    case_id: str
    thread_id: str | None = None
    case: FraudCase | None = None
    evidence: list[EvidenceItem] = Field(default_factory=list)
    summary: str | None = None
    contributing_factors: list[ContributingFactor] = Field(default_factory=list)
    draft_narrative: str | None = None
    recommended_priority: RiskTier | None = None
    output: FraudAnalysisOutput | None = None
    review_status: ReviewStatus | None = None
    memory_context: str | None = None
