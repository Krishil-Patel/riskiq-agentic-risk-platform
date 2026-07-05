from langgraph.graph import END, START, StateGraph

import os

from risk_intelligence_ai.contexts.customer_communication.graph.nodes.assemble_output import assemble_output
from risk_intelligence_ai.contexts.customer_communication.graph.nodes.business_approval import business_approval
from risk_intelligence_ai.contexts.customer_communication.graph.nodes.fill_draft import fill_draft
from risk_intelligence_ai.contexts.customer_communication.graph.nodes.guardrail_check import guardrail_check
from risk_intelligence_ai.contexts.customer_communication.graph.nodes.persist_draft import persist_draft
from risk_intelligence_ai.contexts.customer_communication.graph.nodes.preflight import preflight
from risk_intelligence_ai.contexts.customer_communication.graph.nodes.select_template import select_template
from risk_intelligence_ai.contexts.customer_communication.graph.state import CustomerCommState
from risk_intelligence_ai.platform.langgraph.checkpointer import get_checkpointer
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def _parse(state: CustomerCommState | dict) -> CustomerCommState:
    return CustomerCommState.model_validate(state)


def _route_after_preflight(state: CustomerCommState | dict) -> str:
    if blocking_error(_parse(state)):
        return END
    return "select_template"


def _route_after_select(state: CustomerCommState | dict) -> str:
    if blocking_error(_parse(state)):
        return END
    return "fill_draft"


def _route_after_fill(state: CustomerCommState | dict) -> str:
    comm_state = _parse(state)
    if blocking_error(comm_state):
        return END
    if comm_state.use_fallback:
        return "fallback_plain_template"
    if comm_state.llm_error and comm_state.retry_count <= int(os.environ["MAX_RETRIES"]):
        return "fill_draft"
    return "assemble_output"


def _route_after_guardrail(state: CustomerCommState | dict) -> str:
    comm_state = _parse(state)
    if blocking_error(comm_state):
        return END
    if comm_state.validation_status == "valid":
        return "business_approval"
    if comm_state.validation_status == "fallback" or comm_state.use_fallback:
        return "fallback_plain_template"
    if (
        comm_state.validation_status == "invalid"
        and comm_state.retry_count <= int(os.environ["MAX_RETRIES"])
    ):
        return "fill_draft"
    return "fallback_plain_template"


def _route_after_approval(state: CustomerCommState | dict) -> str:
    comm_state = _parse(state)
    if comm_state.review_status == "approved":
        return "persist_draft"
    return END


def _fallback_plain_template(state: CustomerCommState) -> CustomerCommState:
    updated = assemble_output(state.model_copy(update={"use_fallback": True}))
    return updated.model_copy(update={"validation_status": "fallback"})


def build_graph(*, with_checkpointer: bool = True):
    builder = StateGraph(CustomerCommState)

    builder.add_node("preflight", preflight)
    builder.add_node("select_template", select_template)
    builder.add_node("fill_draft", fill_draft)
    builder.add_node("assemble_output", assemble_output)
    builder.add_node("guardrail_check", guardrail_check)
    builder.add_node("business_approval", business_approval)
    builder.add_node("persist_draft", persist_draft)
    builder.add_node("fallback_plain_template", _fallback_plain_template)

    builder.add_edge(START, "preflight")
    builder.add_conditional_edges("preflight", _route_after_preflight)
    builder.add_conditional_edges("select_template", _route_after_select)
    builder.add_conditional_edges("fill_draft", _route_after_fill)
    builder.add_edge("assemble_output", "guardrail_check")
    builder.add_conditional_edges("guardrail_check", _route_after_guardrail)
    builder.add_edge("fallback_plain_template", "business_approval")
    builder.add_conditional_edges("business_approval", _route_after_approval)
    builder.add_edge("persist_draft", END)

    if with_checkpointer:
        return builder.compile(checkpointer=get_checkpointer())
    return builder.compile()
