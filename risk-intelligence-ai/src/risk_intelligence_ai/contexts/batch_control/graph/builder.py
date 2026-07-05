from __future__ import annotations

import os

from langgraph.graph import END, START, StateGraph

from risk_intelligence_ai.contexts.batch_control.domain.models import BatchIncidentOutput, DatasetImpact
from risk_intelligence_ai.contexts.batch_control.graph.nodes.analyze_dq import analyze_dq
from risk_intelligence_ai.contexts.batch_control.graph.nodes.draft_incident import draft_incident
from risk_intelligence_ai.contexts.batch_control.graph.nodes.intake_failure import intake_failure
from risk_intelligence_ai.contexts.batch_control.graph.nodes.ops_review import ops_review
from risk_intelligence_ai.contexts.batch_control.graph.nodes.persist_draft import persist_draft
from risk_intelligence_ai.contexts.batch_control.graph.nodes.validate_output import validate_output
from risk_intelligence_ai.contexts.batch_control.graph.state import BatchControlState
from risk_intelligence_ai.platform.langgraph.checkpointer import get_checkpointer
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error, max_retries


def _parse(state: BatchControlState | dict) -> BatchControlState:
    return BatchControlState.model_validate(state)


def _route_after_load(state: BatchControlState | dict) -> str:
    if blocking_error(_parse(state)):
        return END
    return "analyze_dq"


def _route_after_draft(state: BatchControlState | dict) -> str:
    batch_state = _parse(state)
    if blocking_error(batch_state):
        return END
    if batch_state.use_fallback:
        return "fallback_incident"
    if batch_state.llm_error and batch_state.retry_count <= max_retries():
        return "draft_incident"
    return "assemble_output"


def _route_after_validate(state: BatchControlState | dict) -> str:
    batch_state = _parse(state)
    if blocking_error(batch_state):
        return END
    if batch_state.validation_status == "valid":
        return "ops_review"
    if batch_state.validation_status == "fallback" or batch_state.use_fallback:
        return "fallback_incident"
    if batch_state.validation_status == "invalid" and batch_state.retry_count <= max_retries():
        return "draft_incident"
    return "fallback_incident"


def _route_after_review(state: BatchControlState | dict) -> str:
    if _parse(state).review_status == "approved":
        return "persist_draft"
    return END


def _assemble_output(state: BatchControlState) -> BatchControlState:
    if blocking_error(state):
        return state
    if state.batch_execution is None or state.incident_draft is None:
        return state.model_copy(update={"data_error": "Missing incident draft context"})
    output = BatchIncidentOutput(
        execution_id=state.execution_id,
        pipeline_name=state.batch_execution.pipeline_name,
        batch_status=state.batch_execution.status,
        summary=state.incident_draft.summary,
        probable_root_cause=state.incident_draft.probable_root_cause,
        recommended_actions=state.incident_draft.recommended_actions,
        affected_datasets=state.incident_draft.affected_datasets,
        failed_rule_ids=state.incident_draft.failed_rule_ids,
        total_failed_records=state.total_failed_records,
    )
    return state.model_copy(update={"output": output})


def _fallback_incident(state: BatchControlState) -> BatchControlState:
    if blocking_error(state):
        return state
    if state.batch_execution is None:
        return state.model_copy(update={"data_error": "Missing batch execution context"})
    dataset_rule_ids: dict[str, list[str]] = {}
    for rule in state.failed_rules:
        dataset_rule_ids.setdefault(rule.dataset_name, []).append(rule.rule_id)
    output = BatchIncidentOutput(
        execution_id=state.execution_id,
        pipeline_name=state.batch_execution.pipeline_name,
        batch_status=state.batch_execution.status,
        summary=f"""Figures-only incident draft for {state.execution_id}:
{len(state.failed_rules)} failed DQ rules across {len(state.affected_counts)} datasets.""",
        probable_root_cause=state.probable_root_cause_hint or "Batch hold remains in effect pending ops review.",
        recommended_actions=[
            "Review the failed DQ rules and dataset-level record counts.",
            "Confirm upstream data freshness and stage-level batch lineage before releasing downstream consumers.",
        ],
        affected_datasets=[
            DatasetImpact(
                dataset_name=dataset_name,
                affected_records=count,
                failed_rule_ids=dataset_rule_ids.get(dataset_name, []),
            )
            for dataset_name, count in state.affected_counts.items()
        ],
        failed_rule_ids=[rule.rule_id for rule in state.failed_rules],
        total_failed_records=state.total_failed_records,
    )
    return state.model_copy(update={"output": output, "validation_status": "fallback", "use_fallback": True})


def build_graph(*, with_checkpointer: bool = True):
    builder = StateGraph(BatchControlState)

    builder.add_node("intake_failure", intake_failure)
    builder.add_node("analyze_dq", analyze_dq)
    builder.add_node("draft_incident", draft_incident)
    builder.add_node("assemble_output", _assemble_output)
    builder.add_node("validate_output", validate_output)
    builder.add_node("fallback_incident", _fallback_incident)
    builder.add_node("ops_review", ops_review)
    builder.add_node("persist_draft", persist_draft)

    builder.add_edge(START, "intake_failure")
    builder.add_conditional_edges("intake_failure", _route_after_load)
    builder.add_edge("analyze_dq", "draft_incident")
    builder.add_conditional_edges("draft_incident", _route_after_draft)
    builder.add_edge("assemble_output", "validate_output")
    builder.add_conditional_edges("validate_output", _route_after_validate)
    builder.add_edge("fallback_incident", "ops_review")
    builder.add_conditional_edges("ops_review", _route_after_review)
    builder.add_edge("persist_draft", END)

    if with_checkpointer:
        return builder.compile(checkpointer=get_checkpointer())
    return builder.compile()
