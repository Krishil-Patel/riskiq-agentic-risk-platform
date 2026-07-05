from __future__ import annotations

from risk_intelligence_ai.contexts.feature_analysis.domain.models import FeatureDefinition, FeatureValueStats
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes._audit import FEATURE_ANALYSIS_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes._deps import get_audit_logger, get_policy_repository
from risk_intelligence_ai.contexts.feature_analysis.graph.state import FeatureAnalysisState
from risk_intelligence_ai.contexts.feature_analysis.tools.registry import (
    get_baseline,
    get_feature_catalog,
    get_feature_stats,
)
from risk_intelligence_ai.platform.cognee.config import dataset_registry
from risk_intelligence_ai.platform.cognee.lifecycle import recall_context
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def load_feature_stats(state: FeatureAnalysisState) -> FeatureAnalysisState:
    if blocking_error(state):
        return state

    current_stats = [FeatureValueStats.model_validate(item) for item in get_feature_stats(state.feature_set, state.publication_id)]
    if not current_stats:
        return state.model_copy(update={"data_error": f"No feature stats found for {state.feature_set}"})

    baseline_stats = {
        item["feature_name"]: FeatureValueStats.model_validate(item)
        for item in get_baseline(state.feature_set)
    }
    definitions = [
        FeatureDefinition.model_validate(item)
        for item in get_feature_catalog([item.feature_name for item in current_stats])
    ]
    catalog_context = "\n".join(f"{d.feature_name}: {d.description}" for d in definitions)
    feature_names = [item.feature_name for item in current_stats]
    fallback_guidance = "\n".join(
        [
            get_policy_repository().get_policy_text("feature_analysis_v1")
            or "Document drift severity, owner, baseline deltas, and retraining implications.",
            catalog_context,
        ]
    ).strip()
    reference_guidance = (
        recall_context(
            dataset_name=dataset_registry()["feature_catalog"],
            query=f"Feature catalog guidance for feature_set={state.feature_set}, features={feature_names}",
            case_id=state.feature_set,
            thread_id=state.thread_id,
        )
        or fallback_guidance
    )

    get_audit_logger().log(
        FEATURE_ANALYSIS_AUDIT_CASE_ID,
        "feature_analysis_load_feature_stats",
        payload={
            "run_id": state.run_id,
            "feature_set": state.feature_set,
            "feature_count": len(current_stats),
        },
    )

    return state.model_copy(
        update={
            "feature_stats": current_stats,
            "baseline_stats": baseline_stats,
            "feature_definitions": definitions,
            "catalog_context": catalog_context,
            "reference_guidance": reference_guidance,
        }
    )
