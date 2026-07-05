import os

from risk_intelligence_ai.contexts.forecast_explanation.agents.explainer import run as run_explainer_agent
from risk_intelligence_ai.contexts.forecast_explanation.graph.state import ForecastState
from risk_intelligence_ai.shared.kernel.diagnostics import append_warning, blocking_error
from risk_intelligence_ai.shared.observability.kill_switch import is_kill_switch_active


def explain_variance(state: ForecastState) -> ForecastState:
    if blocking_error(state):
        return state

    if not state.forecast or not state.actuals:
        return state.model_copy(update={"data_error": "Forecast and actuals required for explanation"})

    if is_kill_switch_active() or state.use_fallback:
        return state.model_copy(
            update={
                "use_fallback": True,
                "warnings": append_warning(
                    state.warnings,
                    "Explanation generation skipped (kill-switch or fallback mode)",
                ),
            }
        )

    try:
        draft = run_explainer_agent(state)
        return state.model_copy(
            update={
                "seasonality_notes": draft.seasonality_notes,
                "variance_summary": draft.variance_summary,
                "narrative": draft.narrative,
                "driver_summaries": draft.drivers,
                "llm_error": None,
            }
        )
    except Exception as exc:
        new_retry = state.retry_count + 1
        update: dict = {
            "retry_count": new_retry,
            "llm_error": str(exc),
            "validation_errors": [*state.validation_errors, f"explain_variance failed: {exc}"],
        }
        if new_retry > int(os.environ["MAX_RETRIES"]):
            update["use_fallback"] = True
        return state.model_copy(update=update)
