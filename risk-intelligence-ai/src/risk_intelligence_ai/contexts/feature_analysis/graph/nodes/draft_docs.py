from __future__ import annotations

from risk_intelligence_ai.contexts.feature_analysis.agents.narrator import run as run_narrator_agent
from risk_intelligence_ai.contexts.feature_analysis.graph.state import FeatureAnalysisState
from risk_intelligence_ai.shared.kernel.diagnostics import append_warning, blocking_error, max_retries
from risk_intelligence_ai.shared.observability.kill_switch import is_kill_switch_active


def draft_docs(state: FeatureAnalysisState) -> FeatureAnalysisState:
    if blocking_error(state):
        return state

    if not state.feature_stats:
        return state.model_copy(update={"data_error": "Missing feature stats"})

    if is_kill_switch_active() or state.use_fallback:
        return state.model_copy(
            update={
                "use_fallback": True,
                "warnings": append_warning(state.warnings, "Feature documentation skipped (kill-switch or fallback mode)"),
            }
        )

    try:
        draft = run_narrator_agent(state)
        return state.model_copy(update={"analysis_draft": draft, "llm_error": None})
    except Exception as exc:
        new_retry = state.retry_count + 1
        update: dict = {
            "retry_count": new_retry,
            "llm_error": str(exc),
            "validation_errors": [*state.validation_errors, f"draft_docs failed: {exc}"],
        }
        if new_retry > max_retries():
            update["use_fallback"] = True
        return state.model_copy(update=update)
