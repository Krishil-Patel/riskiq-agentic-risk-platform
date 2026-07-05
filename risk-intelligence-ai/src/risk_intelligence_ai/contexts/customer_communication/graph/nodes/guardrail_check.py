from risk_intelligence_ai.contexts.customer_communication.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.customer_communication.graph.nodes._helpers import validate_rendered_message
from risk_intelligence_ai.contexts.customer_communication.graph.state import CustomerCommState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error
from risk_intelligence_ai.shared.kernel.validation_retry import apply_validation_retry
from risk_intelligence_ai.shared.policies.customer_comms import check_customer_comms_banned_phrases


def guardrail_check(state: CustomerCommState) -> CustomerCommState:
    if blocking_error(state):
        return state

    if state.use_fallback:
        return state.model_copy(update={"validation_status": "fallback"})

    if not state.output or not state.approved_template:
        return state.model_copy(
            update={
                "validation_status": "invalid",
                "validation_errors": [*state.validation_errors, "No output to validate"],
            }
        )

    errors: list[str] = []

    banned = check_customer_comms_banned_phrases(state.output.draft_body, state.output.subject or "")
    if banned:
        errors.append(f"Banned phrases present: {banned}")

    errors.extend(
        validate_rendered_message(
            template=state.approved_template,
            placeholders_filled=state.output.placeholders_filled,
            draft_body=state.output.draft_body,
            subject=state.output.subject,
        )
    )

    if errors:
        return apply_validation_retry(
            state,
            errors=errors,
            exhausted_warning="Validation retries exhausted; using plain templated fallback",
            invalid_warning="Output validation failed; retrying draft generation",
        )

    get_audit_logger().log(
        state.case_id,
        "customer_comm_guardrail_check",
        payload={"run_id": state.run_id, "status": "valid"},
    )
    return state.model_copy(update={"validation_status": "valid"})
