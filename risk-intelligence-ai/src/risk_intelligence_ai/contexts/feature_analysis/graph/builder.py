from __future__ import annotations

import os

from langgraph.graph import END, START, StateGraph

from risk_intelligence_ai.contexts.feature_analysis.domain.models import FeatureAnalysisOutput
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes.compare_baseline import compare_baseline
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes.draft_docs import draft_docs
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes.load_feature_stats import load_feature_stats
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes.ml_review import ml_review
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes.persist_draft import persist_draft
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes.validate_output import validate_output
from risk_intelligence_ai.contexts.feature_analysis.graph.state import FeatureAnalysisState
from risk_intelligence_ai.platform.langgraph.checkpointer import get_checkpointer
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error, max_retries


def _parse(state: FeatureAnalysisState | dict) -> FeatureAnalysisState:
    return FeatureAnalysisState.model_validate(state)


def _route_after_load(state: FeatureAnalysisState | dict) -> str:
    if blocking_error(_parse(state)):
        return END
    return "compare_baseline"


def _route_after_draft(state: FeatureAnalysisState | dict) -> str:
    feature_state = _parse(state)
    if blocking_error(feature_state):
        return END
    if feature_state.use_fallback:
        return "fallback_drift_report"
    if feature_state.llm_error and feature_state.retry_count <= max_retries():
        return "draft_docs"
    return "assemble_output"


def _route_after_validate(state: FeatureAnalysisState | dict) -> str:
    feature_state = _parse(state)
    if blocking_error(feature_state):
        return END
    if feature_state.validation_status == "valid":
        return "ml_review"
    if feature_state.validation_status == "fallback" or feature_state.use_fallback:
        return "fallback_drift_report"
    if feature_state.validation_status == "invalid" and feature_state.retry_count <= max_retries():
        return "draft_docs"
    return "fallback_drift_report"


def _route_after_review(state: FeatureAnalysisState | dict) -> str:
    if _parse(state).review_status == "approved":
        return "persist_draft"
    return END


def _assemble_output(state: FeatureAnalysisState) -> FeatureAnalysisState:
    if blocking_error(state):
        return state
    if state.analysis_draft is None:
        return state.model_copy(update={"data_error": "Missing feature analysis draft"})
    return state.model_copy(
        update={
            "output": FeatureAnalysisOutput(
                drifting_features=state.drift_metrics,
                data_quality_flags=state.data_quality_flags,
                candidate_features=state.analysis_draft.candidate_features,
                documentation_md=state.analysis_draft.documentation_md,
            )
        }
    )


def _fallback_drift_report(state: FeatureAnalysisState) -> FeatureAnalysisState:
    candidate_lines = "\n".join(f"- {feature}" for feature in state.candidate_features)
    dq_flag_lines = "\n".join(f"- {flag}" for flag in state.data_quality_flags)
    return state.model_copy(
        update={
            "output": FeatureAnalysisOutput(
                drifting_features=state.drift_metrics,
                data_quality_flags=state.data_quality_flags,
                candidate_features=state.candidate_features,
                documentation_md=f"""# Feature Drift Report: {state.feature_set}

## Candidate Features
{candidate_lines}

## Data Quality Flags
{dq_flag_lines}""",
            ),
            "validation_status": "fallback",
            "use_fallback": True,
        }
    )


def build_graph(*, with_checkpointer: bool = True):
    builder = StateGraph(FeatureAnalysisState)
    builder.add_node("load_feature_stats", load_feature_stats)
    builder.add_node("compare_baseline", compare_baseline)
    builder.add_node("draft_docs", draft_docs)
    builder.add_node("assemble_output", _assemble_output)
    builder.add_node("validate_output", validate_output)
    builder.add_node("fallback_drift_report", _fallback_drift_report)
    builder.add_node("ml_review", ml_review)
    builder.add_node("persist_draft", persist_draft)

    builder.add_edge(START, "load_feature_stats")
    builder.add_conditional_edges("load_feature_stats", _route_after_load)
    builder.add_edge("compare_baseline", "draft_docs")
    builder.add_conditional_edges("draft_docs", _route_after_draft)
    builder.add_edge("assemble_output", "validate_output")
    builder.add_conditional_edges("validate_output", _route_after_validate)
    builder.add_edge("fallback_drift_report", "ml_review")
    builder.add_conditional_edges("ml_review", _route_after_review)
    builder.add_edge("persist_draft", END)

    if with_checkpointer:
        return builder.compile(checkpointer=get_checkpointer())
    return builder.compile()
