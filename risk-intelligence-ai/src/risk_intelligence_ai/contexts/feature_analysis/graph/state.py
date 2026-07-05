from __future__ import annotations

from pydantic import Field

from risk_intelligence_ai.contexts.feature_analysis.domain.models import (
    FeatureAnalysisDraft,
    FeatureAnalysisOutput,
    FeatureDefinition,
    FeatureDriftResult,
    FeatureReviewStatus,
    FeatureValueStats,
)
from risk_intelligence_ai.shared.kernel.diagnostics import AgentDiagnostics


class FeatureAnalysisState(AgentDiagnostics):
    feature_set: str
    publication_id: str | None = None
    thread_id: str | None = None
    feature_stats: list[FeatureValueStats] = Field(default_factory=list)
    baseline_stats: dict[str, FeatureValueStats] = Field(default_factory=dict)
    drift_metrics: list[FeatureDriftResult] = Field(default_factory=list)
    data_quality_flags: list[str] = Field(default_factory=list)
    candidate_features: list[str] = Field(default_factory=list)
    feature_definitions: list[FeatureDefinition] = Field(default_factory=list)
    catalog_context: str | None = None
    reference_guidance: str | None = None
    analysis_draft: FeatureAnalysisDraft | None = None
    output: FeatureAnalysisOutput | None = None
    review_status: FeatureReviewStatus | None = None
    approver_id: str | None = None
    human_feedback: str | None = None
