from __future__ import annotations

from risk_intelligence_ai.contexts.model_validation.graph.nodes._audit import MODEL_VALIDATION_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.model_validation.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.model_validation.graph.state import ModelValidationState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error
from risk_intelligence_ai.shared.kernel.validation_retry import apply_validation_retry
from risk_intelligence_ai.shared.policies.no_determination import check_banned_phrases


def validate_output(state: ModelValidationState) -> ModelValidationState:
    if blocking_error(state):
        return state
    if state.use_fallback:
        return state.model_copy(update={"validation_status": "fallback"})
    if not state.output:
        return state.model_copy(
            update={
                "validation_status": "invalid",
                "validation_errors": [*state.validation_errors, "No output to validate"],
            }
        )

    errors: list[str] = []
    output = state.output
    if sorted(output.passed_controls) != sorted(state.passed_controls):
        errors.append("Output passed_controls do not match deterministic threshold comparison")
    if sorted(output.failed_controls) != sorted(state.failed_controls):
        errors.append("Output failed_controls do not match deterministic threshold comparison")
    if output.recommendation == "approve" and output.failed_controls:
        errors.append("Output recommendation cannot approve when failed controls exist")

    banned = check_banned_phrases(output.evidence_pack)
    if banned:
        errors.append(f"Banned phrases present: {banned}")

    if errors:
        return apply_validation_retry(
            state,
            errors=errors,
            exhausted_warning="Validation retries exhausted; using deterministic threshold fallback",
            invalid_warning="Model validation output failed checks; retrying evidence draft",
        )

    get_audit_logger().log(
        MODEL_VALIDATION_AUDIT_CASE_ID,
        "model_validation_validate_output",
        payload={"run_id": state.run_id, "model_version": state.model_version, "status": "valid"},
    )
    return state.model_copy(update={"validation_status": "valid"})
