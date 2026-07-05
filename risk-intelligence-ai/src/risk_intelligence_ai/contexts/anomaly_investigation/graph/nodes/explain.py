import os
from risk_intelligence_ai.contexts.anomaly_investigation.agents.explainer import run as run_explainer_agent
from risk_intelligence_ai.contexts.anomaly_investigation.graph.state import AnomalyState
from risk_intelligence_ai.shared.kernel.diagnostics import append_warning, blocking_error
from risk_intelligence_ai.shared.observability.kill_switch import is_kill_switch_active


def explain(state: AnomalyState) -> AnomalyState:
    if blocking_error(state):
        return state

    if not state.evidence:
        return state.model_copy(update={"data_error": "No evidence provided"})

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
                "explanation": draft.explanation,
                "likely_cause_class": draft.likely_cause_class,
                "confidence_qualitative": draft.confidence_qualitative,
                "evidence_items": draft.evidence,
                "llm_error": None,
            }
        )
    except Exception as exc:
        new_retry = state.retry_count + 1
        update: dict = {
            "retry_count": new_retry,
            "llm_error": str(exc),
            "validation_errors": [*state.validation_errors, f"explain failed: {exc}"],
        }
        if new_retry > int(os.environ["MAX_RETRIES"]):
            update["use_fallback"] = True
        return state.model_copy(update=update)
