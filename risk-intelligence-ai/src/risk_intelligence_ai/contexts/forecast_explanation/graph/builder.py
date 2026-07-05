from langgraph.graph import END, START, StateGraph

import os

from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes.assemble_output import assemble_output
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes.explain_variance import explain_variance
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes.load_actuals import load_actuals
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes.load_forecast import load_forecast
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes.persist_draft import persist_draft
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes.validate_output import validate_output
from risk_intelligence_ai.contexts.forecast_explanation.graph.state import ForecastState
from risk_intelligence_ai.platform.langgraph.checkpointer import get_checkpointer
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def _parse(state: ForecastState | dict) -> ForecastState:
    return ForecastState.model_validate(state)


def _route_after_load_forecast(state: ForecastState | dict) -> str:
    if blocking_error(_parse(state)):
        return END
    return "load_actuals"


def _route_after_load_actuals(state: ForecastState | dict) -> str:
    if blocking_error(_parse(state)):
        return END
    return "explain_variance"


def _route_after_explain(state: ForecastState | dict) -> str:
    forecast_state = _parse(state)
    if blocking_error(forecast_state):
        return END
    if forecast_state.use_fallback:
        return "fallback_numeric"
    if forecast_state.llm_error and forecast_state.retry_count <= int(os.environ["MAX_RETRIES"]):
        return "explain_variance"
    return "assemble_output"


def _route_after_validate(state: ForecastState | dict) -> str:
    forecast_state = _parse(state)
    if blocking_error(forecast_state):
        return END
    if forecast_state.validation_status == "valid":
        return "persist_draft"
    if forecast_state.validation_status == "fallback" or forecast_state.use_fallback:
        return "fallback_numeric"
    if (
        forecast_state.validation_status == "invalid"
        and forecast_state.retry_count <= int(os.environ["MAX_RETRIES"])
    ):
        return "explain_variance"
    return "fallback_numeric"


def _fallback_numeric(state: ForecastState) -> ForecastState:
    updated = assemble_output(state.model_copy(update={"use_fallback": True}))
    return updated.model_copy(update={"validation_status": "fallback"})


def build_graph(*, with_checkpointer: bool = True):
    builder = StateGraph(ForecastState)

    builder.add_node("load_forecast", load_forecast)
    builder.add_node("load_actuals", load_actuals)
    builder.add_node("explain_variance", explain_variance)
    builder.add_node("assemble_output", assemble_output)
    builder.add_node("validate_output", validate_output)
    builder.add_node("persist_draft", persist_draft)
    builder.add_node("fallback_numeric", _fallback_numeric)

    builder.add_edge(START, "load_forecast")
    builder.add_conditional_edges("load_forecast", _route_after_load_forecast)
    builder.add_conditional_edges("load_actuals", _route_after_load_actuals)
    builder.add_conditional_edges("explain_variance", _route_after_explain)
    builder.add_edge("assemble_output", "validate_output")
    builder.add_conditional_edges("validate_output", _route_after_validate)
    builder.add_edge("fallback_numeric", "persist_draft")
    builder.add_edge("persist_draft", END)

    if with_checkpointer:
        return builder.compile(checkpointer=get_checkpointer())
    return builder.compile()
