from __future__ import annotations

import os

from langgraph.graph import END, START, StateGraph

from risk_intelligence_ai.contexts.model_validation.domain.models import ModelValidationOutput
from risk_intelligence_ai.contexts.model_validation.graph.nodes.compare_thresholds import compare_thresholds
from risk_intelligence_ai.contexts.model_validation.graph.nodes.draft_evidence import draft_evidence
from risk_intelligence_ai.contexts.model_validation.graph.nodes.load_eval import load_eval
from risk_intelligence_ai.contexts.model_validation.graph.nodes.model_risk_review import model_risk_review
from risk_intelligence_ai.contexts.model_validation.graph.nodes.persist_draft import persist_draft
from risk_intelligence_ai.contexts.model_validation.graph.nodes.validate_output import validate_output
from risk_intelligence_ai.contexts.model_validation.graph.state import ModelValidationState
from risk_intelligence_ai.platform.langgraph.checkpointer import get_checkpointer
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error, max_retries


def _parse(state: ModelValidationState | dict) -> ModelValidationState:
    return ModelValidationState.model_validate(state)


def _route_after_load(state: ModelValidationState | dict) -> str:
    if blocking_error(_parse(state)):
        return END
    return "compare_thresholds"


def _route_after_draft(state: ModelValidationState | dict) -> str:
    validation_state = _parse(state)
    if blocking_error(validation_state):
        return END
    if validation_state.use_fallback:
        return "fallback_threshold_report"
    if validation_state.llm_error and validation_state.retry_count <= max_retries():
        return "draft_evidence"
    return "assemble_output"


def _route_after_validate(state: ModelValidationState | dict) -> str:
    validation_state = _parse(state)
    if blocking_error(validation_state):
        return END
    if validation_state.validation_status == "valid":
        return "model_risk_review"
    if validation_state.validation_status == "fallback" or validation_state.use_fallback:
        return "fallback_threshold_report"
    if validation_state.validation_status == "invalid" and validation_state.retry_count <= max_retries():
        return "draft_evidence"
    return "fallback_threshold_report"


def _route_after_review(state: ModelValidationState | dict) -> str:
    if _parse(state).review_status == "approved":
        return "persist_draft"
    return END


def _assemble_output(state: ModelValidationState) -> ModelValidationState:
    if blocking_error(state):
        return state
    if state.validation_draft is None:
        return state.model_copy(update={"data_error": "Missing validation draft"})
    return state.model_copy(
        update={
            "output": ModelValidationOutput(
                passed_controls=state.passed_controls,
                failed_controls=state.failed_controls,
                evidence_pack=state.validation_draft.evidence_pack,
                recommendation=state.validation_draft.recommendation,
            )
        }
    )


def _fallback_threshold_report(state: ModelValidationState) -> ModelValidationState:
    recommendation = "approve"
    if state.failed_controls:
        recommendation = "conditional" if len(state.failed_controls) <= 1 else "reject"
    passed_lines = "\n".join(f"- {item}" for item in state.passed_controls)
    failed_lines = "\n".join(f"- {item}" for item in state.failed_controls)
    drift_lines = "\n".join(f"- {item}" for item in state.feature_drift_flags)
    return state.model_copy(
        update={
            "output": ModelValidationOutput(
                passed_controls=state.passed_controls,
                failed_controls=state.failed_controls,
                evidence_pack=f"""# Model Validation Report: {state.model_version}

## Passed Controls
{passed_lines}

## Failed Controls
{failed_lines}

## Feature Drift Flags
{drift_lines}""",
                recommendation=recommendation,  # type: ignore[arg-type]
            ),
            "validation_status": "fallback",
            "use_fallback": True,
        }
    )


def build_graph(*, with_checkpointer: bool = True):
    builder = StateGraph(ModelValidationState)
    builder.add_node("load_eval", load_eval)
    builder.add_node("compare_thresholds", compare_thresholds)
    builder.add_node("draft_evidence", draft_evidence)
    builder.add_node("assemble_output", _assemble_output)
    builder.add_node("validate_output", validate_output)
    builder.add_node("fallback_threshold_report", _fallback_threshold_report)
    builder.add_node("model_risk_review", model_risk_review)
    builder.add_node("persist_draft", persist_draft)

    builder.add_edge(START, "load_eval")
    builder.add_conditional_edges("load_eval", _route_after_load)
    builder.add_edge("compare_thresholds", "draft_evidence")
    builder.add_conditional_edges("draft_evidence", _route_after_draft)
    builder.add_edge("assemble_output", "validate_output")
    builder.add_conditional_edges("validate_output", _route_after_validate)
    builder.add_edge("fallback_threshold_report", "model_risk_review")
    builder.add_conditional_edges("model_risk_review", _route_after_review)
    builder.add_edge("persist_draft", END)

    if with_checkpointer:
        return builder.compile(checkpointer=get_checkpointer())
    return builder.compile()
