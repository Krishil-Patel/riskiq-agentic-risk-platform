from __future__ import annotations

from risk_intelligence_ai.contexts.feature_analysis.graph.nodes._deps import get_feature_repository
from risk_intelligence_ai.shared.security.tool_allowlist import is_feature_analysis_tool_allowed


def get_feature_stats(feature_set: str, publication_id: str | None = None) -> list[dict]:
    if not is_feature_analysis_tool_allowed("get_feature_stats"):
        raise PermissionError("Tool get_feature_stats not allowed")
    return get_feature_repository().get_feature_stats(feature_set, publication_id)


def get_baseline(feature_set: str) -> list[dict]:
    if not is_feature_analysis_tool_allowed("get_baseline"):
        raise PermissionError("Tool get_baseline not allowed")
    return get_feature_repository().get_baseline(feature_set)


def get_feature_catalog(feature_names: list[str]) -> list[dict]:
    if not is_feature_analysis_tool_allowed("rag_feature_catalog"):
        raise PermissionError("Tool rag_feature_catalog not allowed")
    return get_feature_repository().get_feature_definitions(feature_names)
