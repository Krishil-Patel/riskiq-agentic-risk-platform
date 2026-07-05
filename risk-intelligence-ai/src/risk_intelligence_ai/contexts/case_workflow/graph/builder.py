from langgraph.graph import END, START, StateGraph

import os

from risk_intelligence_ai.contexts.case_workflow.graph.nodes.assemble_output import assemble_output
from risk_intelligence_ai.contexts.case_workflow.graph.nodes.human_review import human_review
from risk_intelligence_ai.contexts.case_workflow.graph.nodes.persist_workflow import persist_workflow
from risk_intelligence_ai.contexts.case_workflow.graph.nodes.preflight import preflight
from risk_intelligence_ai.contexts.case_workflow.graph.nodes.refresh_upstream import refresh_upstream
from risk_intelligence_ai.contexts.case_workflow.graph.nodes.run_coordinator import run_coordinator
from risk_intelligence_ai.contexts.case_workflow.graph.nodes.run_upstream_investigations import (
    run_upstream_investigations,
)
from risk_intelligence_ai.contexts.case_workflow.graph.nodes.validate_output import validate_output
from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.platform.langgraph.checkpointer import get_checkpointer
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def _parse(state: WorkflowState | dict) -> WorkflowState:
    return WorkflowState.model_validate(state)


def _route_after_preflight(state: WorkflowState | dict) -> str:
    if blocking_error(_parse(state)):
        return END
    return "run_upstream_investigations"


def _route_after_upstream(state: WorkflowState | dict) -> str:
    if blocking_error(_parse(state)):
        return END
    return "run_coordinator"


def _route_after_coordinator(state: WorkflowState | dict) -> str:
    workflow_state = _parse(state)
    if blocking_error(workflow_state):
        return END
    if workflow_state.llm_error and workflow_state.retry_count <= int(os.environ["MAX_RETRIES"]):
        return "run_coordinator"
    return "refresh_upstream"


def _route_after_refresh(state: WorkflowState | dict) -> str:
    if blocking_error(_parse(state)):
        return END
    return "assemble_output"


def _route_after_validate(state: WorkflowState | dict) -> str:
    workflow_state = _parse(state)
    if blocking_error(workflow_state):
        return END
    if workflow_state.validation_status == "valid":
        return "human_review"
    if workflow_state.validation_status == "fallback" or workflow_state.use_fallback:
        return "fallback_summary"
    if (
        workflow_state.validation_status == "invalid"
        and workflow_state.retry_count <= int(os.environ["MAX_RETRIES"])
    ):
        return "run_coordinator"
    return "fallback_summary"


def _route_after_review(state: WorkflowState | dict) -> str:
    workflow_state = _parse(state)
    if workflow_state.review_status == "approved":
        return "persist_workflow"
    return END


def _fallback_summary(state: WorkflowState) -> WorkflowState:
    from risk_intelligence_ai.contexts.case_workflow.graph.nodes._helpers import build_fallback_summary

    updated = state.model_copy(
        update={
            "coordination_summary": build_fallback_summary(state),
            "use_fallback": True,
        }
    )
    return assemble_output(updated.model_copy(update={"validation_status": "fallback"}))


def build_graph(*, with_checkpointer: bool = True):
    builder = StateGraph(WorkflowState)

    builder.add_node("preflight", preflight)
    builder.add_node("run_upstream_investigations", run_upstream_investigations)
    builder.add_node("run_coordinator", run_coordinator)
    builder.add_node("refresh_upstream", refresh_upstream)
    builder.add_node("assemble_output", assemble_output)
    builder.add_node("validate_output", validate_output)
    builder.add_node("human_review", human_review)
    builder.add_node("persist_workflow", persist_workflow)
    builder.add_node("fallback_summary", _fallback_summary)

    builder.add_edge(START, "preflight")
    builder.add_conditional_edges("preflight", _route_after_preflight)
    builder.add_conditional_edges("run_upstream_investigations", _route_after_upstream)
    builder.add_conditional_edges("run_coordinator", _route_after_coordinator)
    builder.add_conditional_edges("refresh_upstream", _route_after_refresh)
    builder.add_edge("assemble_output", "validate_output")
    builder.add_conditional_edges("validate_output", _route_after_validate)
    builder.add_edge("fallback_summary", "human_review")
    builder.add_conditional_edges("human_review", _route_after_review)
    builder.add_edge("persist_workflow", END)

    if with_checkpointer:
        return builder.compile(checkpointer=get_checkpointer())
    return builder.compile()
