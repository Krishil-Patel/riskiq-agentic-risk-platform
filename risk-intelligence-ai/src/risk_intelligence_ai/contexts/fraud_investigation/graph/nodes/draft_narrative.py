import os
from risk_intelligence_ai.contexts.fraud_investigation.agents.narrative import run as run_narrative_agent
from risk_intelligence_ai.contexts.fraud_investigation.graph.state import FraudState
from risk_intelligence_ai.shared.kernel.diagnostics import append_warning, blocking_error
from risk_intelligence_ai.shared.observability.kill_switch import is_kill_switch_active


def draft_narrative(state: FraudState) -> FraudState:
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
                    "Narrative generation skipped (kill-switch or fallback mode)",
                ),
            }
        )

    try:
        draft = run_narrative_agent(state)
        return state.model_copy(
            update={
                "summary": draft.summary,
                "contributing_factors": draft.contributing_factors,
                "draft_narrative": draft.draft_narrative,
                "llm_error": None,
            }
        )
    except Exception as exc:
        new_retry = state.retry_count + 1
        update: dict = {
            "retry_count": new_retry,
            "llm_error": str(exc),
            "validation_errors": [*state.validation_errors, f"draft_narrative failed: {exc}"],
        }
        if new_retry > int(os.environ["MAX_RETRIES"]):
            update["use_fallback"] = True
        return state.model_copy(update=update)
