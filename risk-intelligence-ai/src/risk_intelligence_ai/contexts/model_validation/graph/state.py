from __future__ import annotations

from pydantic import Field

from risk_intelligence_ai.contexts.model_validation.domain.models import (
    ModelEvaluation,
    ModelExperiment,
    ModelReviewStatus,
    ModelThresholds,
    ModelValidationDraft,
    ModelValidationOutput,
)
from risk_intelligence_ai.shared.kernel.diagnostics import AgentDiagnostics


class ModelValidationState(AgentDiagnostics):
    model_version: str
    experiment_id: str | None = None
    thread_id: str | None = None
    metrics: ModelEvaluation | None = None
    experiment: ModelExperiment | None = None
    thresholds: ModelThresholds | None = None
    passed_controls: list[str] = Field(default_factory=list)
    failed_controls: list[str] = Field(default_factory=list)
    feature_analysis_ref: str | None = None
    feature_drift_flags: list[str] = Field(default_factory=list)
    standards_context: str | None = None
    validation_draft: ModelValidationDraft | None = None
    output: ModelValidationOutput | None = None
    review_status: ModelReviewStatus | None = None
    approver_id: str | None = None
    human_feedback: str | None = None
