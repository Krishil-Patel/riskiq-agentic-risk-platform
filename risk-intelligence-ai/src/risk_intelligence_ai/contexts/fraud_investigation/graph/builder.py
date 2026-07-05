from langgraph.graph import END, START, StateGraph

import os

from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes.assemble_evidence import (
    assemble_evidence,
)
from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes.draft_narrative import (
    draft_narrative,
)
from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes.load_case import load_case
from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes.persist_draft import (
    persist_draft,
)
from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes.recommend_priority import (
    recommend_priority,
)
from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes.validate_output import (
    validate_output,
)
from risk_intelligence_ai.contexts.fraud_investigation.graph.state import FraudState
from risk_intelligence_ai.platform.langgraph.checkpointer import get_checkpointer
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def _parse(state: FraudState | dict) -> FraudState:
    return FraudState.model_validate(state)


def _route_after_load(state: FraudState | dict) -> str:
    if blocking_error(_parse(state)):
        return END
    return "assemble_evidence"


def _route_after_assemble(state: FraudState | dict) -> str:
    if blocking_error(_parse(state)):
        return END
    return "draft_narrative"


def _route_after_draft(state: FraudState | dict) -> str:
    fraud_state = _parse(state)
    if blocking_error(fraud_state):
        return END
    if fraud_state.use_fallback:
        return "fallback_evidence"
    if fraud_state.llm_error and fraud_state.retry_count <= int(os.environ["MAX_RETRIES"]):
        return "draft_narrative"
    return "recommend_priority"


def _route_after_validate(state: FraudState | dict) -> str:
    fraud_state = _parse(state)
    if blocking_error(fraud_state):
        return END
    if fraud_state.validation_status == "valid":
        return "persist_draft"
    if fraud_state.validation_status == "fallback" or fraud_state.use_fallback:
        return "fallback_evidence"
    if fraud_state.validation_status == "invalid" and fraud_state.retry_count <= int(os.environ["MAX_RETRIES"]):
        return "draft_narrative"
    return "fallback_evidence"


def _fallback_evidence(state: FraudState) -> FraudState:
    updated = recommend_priority(state.model_copy(update={"use_fallback": True}))
    return updated.model_copy(update={"validation_status": "fallback"})


def build_graph(*, with_checkpointer: bool = True):
    builder = StateGraph(FraudState)

    builder.add_node("load_case", load_case)
    builder.add_node("assemble_evidence", assemble_evidence)
    builder.add_node("draft_narrative", draft_narrative)
    builder.add_node("recommend_priority", recommend_priority)
    builder.add_node("validate_output", validate_output)
    builder.add_node("persist_draft", persist_draft)
    builder.add_node("fallback_evidence", _fallback_evidence)

    builder.add_edge(START, "load_case")
    builder.add_conditional_edges("load_case", _route_after_load)
    builder.add_conditional_edges("assemble_evidence", _route_after_assemble)
    builder.add_conditional_edges("draft_narrative", _route_after_draft)
    builder.add_edge("recommend_priority", "validate_output")
    builder.add_conditional_edges("validate_output", _route_after_validate)
    builder.add_edge("fallback_evidence", "persist_draft")
    builder.add_edge("persist_draft", END)

    if with_checkpointer:
        return builder.compile(checkpointer=get_checkpointer())
    return builder.compile()
