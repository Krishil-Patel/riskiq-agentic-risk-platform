from langgraph.graph import END, START, StateGraph

import os
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes.assemble_output import (
    assemble_output,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes.compare_peer import (
    compare_peer,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes.explain import explain
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes.load_anomaly import (
    load_anomaly,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes.persist_draft import (
    persist_draft,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes.validate_output import (
    validate_output,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.state import AnomalyState
from risk_intelligence_ai.platform.langgraph.checkpointer import get_checkpointer
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def _parse(state: AnomalyState | dict) -> AnomalyState:
    return AnomalyState.model_validate(state)


def _route_after_load(state: AnomalyState | dict) -> str:
    if blocking_error(_parse(state)):
        return END
    return "compare_peer"


def _route_after_compare(state: AnomalyState | dict) -> str:
    if blocking_error(_parse(state)):
        return END
    return "explain"


def _route_after_explain(state: AnomalyState | dict) -> str:
    anomaly_state = _parse(state)
    if blocking_error(anomaly_state):
        return END
    if anomaly_state.use_fallback:
        return "fallback_numeric"
    if anomaly_state.llm_error and anomaly_state.retry_count <= int(os.environ["MAX_RETRIES"]):
        return "explain"
    return "assemble_output"


def _route_after_validate(state: AnomalyState | dict) -> str:
    anomaly_state = _parse(state)
    if blocking_error(anomaly_state):
        return END
    if anomaly_state.validation_status == "valid":
        return "persist_draft"
    if anomaly_state.validation_status == "fallback" or anomaly_state.use_fallback:
        return "fallback_numeric"
    if (
        anomaly_state.validation_status == "invalid"
        and anomaly_state.retry_count <= int(os.environ["MAX_RETRIES"])
    ):
        return "explain"
    return "fallback_numeric"


def _fallback_numeric(state: AnomalyState) -> AnomalyState:
    updated = assemble_output(state.model_copy(update={"use_fallback": True}))
    return updated.model_copy(update={"validation_status": "fallback"})


def build_graph(*, with_checkpointer: bool = True):
    builder = StateGraph(AnomalyState)

    builder.add_node("load_anomaly", load_anomaly)
    builder.add_node("compare_peer", compare_peer)
    builder.add_node("explain", explain)
    builder.add_node("assemble_output", assemble_output)
    builder.add_node("validate_output", validate_output)
    builder.add_node("persist_draft", persist_draft)
    builder.add_node("fallback_numeric", _fallback_numeric)

    builder.add_edge(START, "load_anomaly")
    builder.add_conditional_edges("load_anomaly", _route_after_load)
    builder.add_conditional_edges("compare_peer", _route_after_compare)
    builder.add_conditional_edges("explain", _route_after_explain)
    builder.add_edge("assemble_output", "validate_output")
    builder.add_conditional_edges("validate_output", _route_after_validate)
    builder.add_edge("fallback_numeric", "persist_draft")
    builder.add_edge("persist_draft", END)

    if with_checkpointer:
        return builder.compile(checkpointer=get_checkpointer())
    return builder.compile()
