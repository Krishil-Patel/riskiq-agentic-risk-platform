import os

from risk_intelligence_ai.contexts.customer_communication.agents.composer import run as run_composer_agent
from risk_intelligence_ai.contexts.customer_communication.domain.models import MessageDraft
from risk_intelligence_ai.contexts.customer_communication.graph.nodes._helpers import (
    normalize_placeholders_filled,
)
from risk_intelligence_ai.contexts.customer_communication.graph.state import CustomerCommState
from risk_intelligence_ai.shared.kernel.diagnostics import append_warning, blocking_error
from risk_intelligence_ai.shared.observability.kill_switch import is_kill_switch_active


def fill_draft(state: CustomerCommState) -> CustomerCommState:
    if blocking_error(state):
        return state

    if state.case_summary is None or state.approved_template is None:
        return state.model_copy(update={"data_error": "Missing case summary or approved template"})

    if is_kill_switch_active() or state.use_fallback:
        return state.model_copy(
            update={
                "use_fallback": True,
                "warnings": append_warning(
                    state.warnings,
                    "Draft generation skipped (kill-switch or fallback mode)",
                ),
            }
        )

    try:
        draft = run_composer_agent(state)
        placeholders, normalization_warnings = normalize_placeholders_filled(
            draft.placeholders_filled,
            template=state.approved_template,
            case_summary=state.case_summary,
        )
        warnings = list(state.warnings)
        for message in normalization_warnings:
            warnings = append_warning(warnings, message)

        normalized_draft = MessageDraft(placeholders_filled=placeholders)
        return state.model_copy(
            update={
                "message_draft": normalized_draft,
                "placeholders_filled": placeholders,
                "llm_error": None,
                "warnings": warnings,
            }
        )
    except Exception as exc:
        new_retry = state.retry_count + 1
        update: dict = {
            "retry_count": new_retry,
            "llm_error": str(exc),
            "validation_errors": [*state.validation_errors, f"fill_draft failed: {exc}"],
        }
        if new_retry > int(os.environ["MAX_RETRIES"]):
            update["use_fallback"] = True
        return state.model_copy(update=update)
