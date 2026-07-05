from __future__ import annotations

from risk_intelligence_ai.contexts.model_validation.graph.nodes._deps import (
    get_feature_repository,
    get_model_repository,
)
from risk_intelligence_ai.shared.security.tool_allowlist import is_model_validation_tool_allowed


def get_model_evaluation(model_version: str, experiment_id: str | None = None) -> dict | None:
    if not is_model_validation_tool_allowed("get_model_evaluation"):
        raise PermissionError("Tool get_model_evaluation not allowed")
    return get_model_repository().get_model_evaluation(model_version, experiment_id)


def get_thresholds(model_name: str) -> dict | None:
    if not is_model_validation_tool_allowed("get_thresholds"):
        raise PermissionError("Tool get_thresholds not allowed")
    return get_model_repository().get_thresholds(model_name)


def get_model_experiment(experiment_id: str) -> dict | None:
    if not is_model_validation_tool_allowed("get_model_evaluation"):
        raise PermissionError("Tool get_model_evaluation not allowed")
    return get_model_repository().get_model_experiment(experiment_id)


def get_feature_analysis_draft(feature_set: str, publication_id: str | None) -> dict | None:
    if not is_model_validation_tool_allowed("get_feature_analysis_ref"):
        raise PermissionError("Tool get_feature_analysis_ref not allowed")
    return get_feature_repository().get_analysis_draft(feature_set, publication_id)
