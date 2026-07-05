from langgraph.graph import END, START, StateGraph

import os

from risk_intelligence_ai.contexts.reporting.graph.nodes.assemble_output import assemble_output
from risk_intelligence_ai.contexts.reporting.graph.nodes.cite_sources import cite_sources
from risk_intelligence_ai.contexts.reporting.graph.nodes.draft_narrative import draft_narrative
from risk_intelligence_ai.contexts.reporting.graph.nodes.load_report_data import load_report_data
from risk_intelligence_ai.contexts.reporting.graph.nodes.persist_draft import persist_draft
from risk_intelligence_ai.contexts.reporting.graph.nodes.reporting_review import reporting_review
from risk_intelligence_ai.contexts.reporting.graph.nodes.validate_output import validate_output
from risk_intelligence_ai.contexts.reporting.graph.state import ReportingState
from risk_intelligence_ai.platform.langgraph.checkpointer import get_checkpointer
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def _parse(state: ReportingState | dict) -> ReportingState:
    return ReportingState.model_validate(state)


def _route_after_load(state: ReportingState | dict) -> str:
    if blocking_error(_parse(state)):
        return END
    return "draft_narrative"


def _route_after_draft(state: ReportingState | dict) -> str:
    reporting_state = _parse(state)
    if blocking_error(reporting_state):
        return END
    if reporting_state.use_fallback:
        return "fallback_figures_only"
    if reporting_state.llm_error and reporting_state.retry_count <= int(os.environ["MAX_RETRIES"]):
        return "draft_narrative"
    return "cite_sources"


def _route_after_validate(state: ReportingState | dict) -> str:
    reporting_state = _parse(state)
    if blocking_error(reporting_state):
        return END
    if reporting_state.validation_status == "valid":
        return "reporting_review"
    if reporting_state.validation_status == "fallback" or reporting_state.use_fallback:
        return "fallback_figures_only"
    if (
        reporting_state.validation_status == "invalid"
        and reporting_state.retry_count <= int(os.environ["MAX_RETRIES"])
    ):
        return "draft_narrative"
    return "fallback_figures_only"


def _route_after_approval(state: ReportingState | dict) -> str:
    reporting_state = _parse(state)
    if reporting_state.review_status == "approved":
        return "persist_draft"
    return END


def _fallback_figures_only(state: ReportingState) -> ReportingState:
    updated = assemble_output(state.model_copy(update={"use_fallback": True}))
    return updated.model_copy(update={"validation_status": "fallback"})


def build_graph(*, with_checkpointer: bool = True):
    builder = StateGraph(ReportingState)

    builder.add_node("load_report_data", load_report_data)
    builder.add_node("draft_narrative", draft_narrative)
    builder.add_node("cite_sources", cite_sources)
    builder.add_node("assemble_output", assemble_output)
    builder.add_node("validate_output", validate_output)
    builder.add_node("reporting_review", reporting_review)
    builder.add_node("persist_draft", persist_draft)
    builder.add_node("fallback_figures_only", _fallback_figures_only)

    builder.add_edge(START, "load_report_data")
    builder.add_conditional_edges("load_report_data", _route_after_load)
    builder.add_conditional_edges("draft_narrative", _route_after_draft)
    builder.add_edge("cite_sources", "assemble_output")
    builder.add_edge("assemble_output", "validate_output")
    builder.add_conditional_edges("validate_output", _route_after_validate)
    builder.add_edge("fallback_figures_only", "reporting_review")
    builder.add_conditional_edges("reporting_review", _route_after_approval)
    builder.add_edge("persist_draft", END)

    if with_checkpointer:
        return builder.compile(checkpointer=get_checkpointer())
    return builder.compile()
