from pydantic import Field

from risk_intelligence_ai.contexts.reporting.domain.models import (
    KeyMovement,
    ReportMetric,
    ReportNarrativeDraft,
    ReportNarrativeOutput,
    ReportingReviewStatus,
)
from risk_intelligence_ai.shared.kernel.diagnostics import AgentDiagnostics


class ReportingState(AgentDiagnostics):
    report_id: str
    thread_id: str | None = None
    period: str | None = None
    metrics: list[ReportMetric] = Field(default_factory=list)
    report_dataset: dict | None = None
    current_forecast_explanation: dict | None = None
    metric_definitions: list[dict] = Field(default_factory=list)
    reference_guidance: str | None = None
    narrative_draft: ReportNarrativeDraft | None = None
    cited_datasets: list[str] = Field(default_factory=list)
    output: ReportNarrativeOutput | None = None
    review_status: ReportingReviewStatus | None = None
    approver_id: str | None = None
    human_feedback: str | None = None
    memory_context: str | None = None
