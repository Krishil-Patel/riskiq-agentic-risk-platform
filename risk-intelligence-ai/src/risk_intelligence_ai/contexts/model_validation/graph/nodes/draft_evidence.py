from __future__ import annotations

from risk_intelligence_ai.contexts.model_validation.agents.narrator import run as run_narrator_agent
from risk_intelligence_ai.contexts.model_validation.graph.state import ModelValidationState
from risk_intelligence_ai.shared.kernel.diagnostics import append_warning, blocking_error, max_retries
from risk_intelligence_ai.shared.observability.kill_switch import is_kill_switch_active


def draft_evidence(state: ModelValidationState) -> ModelValidationState:
    if blocking_error(state):
        return state
    if state.metrics is None:
        return state.model_copy(update={"data_error": "Missing model evaluation context"})
    if is_kill_switch_active() or state.use_fallback:
        return state.model_copy(
            update={
                "use_fallback": True,
                "warnings": append_warning(state.warnings, "Validation evidence drafting skipped (kill-switch or fallback mode)"),
            }
        )
    try:
        draft = run_narrator_agent(state)
        return state.model_copy(update={"validation_draft": draft, "llm_error": None})
    except Exception as exc:
        new_retry = state.retry_count + 1
        update: dict = {
            "retry_count": new_retry,
            "llm_error": str(exc),
            "validation_errors": [*state.validation_errors, f"draft_evidence failed: {exc}"],
        }
        if new_retry > max_retries():
            update["use_fallback"] = True
        return state.model_copy(update=update)
