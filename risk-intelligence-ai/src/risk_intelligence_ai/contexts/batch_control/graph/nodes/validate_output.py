from __future__ import annotations

from risk_intelligence_ai.contexts.batch_control.graph.nodes._audit import BATCH_CONTROL_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.batch_control.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.batch_control.graph.state import BatchControlState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error
from risk_intelligence_ai.shared.kernel.validation_retry import apply_validation_retry
from risk_intelligence_ai.shared.policies.no_determination import check_banned_phrases


def validate_output(state: BatchControlState) -> BatchControlState:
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

    if output.execution_id != state.execution_id:
        errors.append("Output execution_id does not match requested execution")
    if sorted(output.failed_rule_ids) != sorted(rule.rule_id for rule in state.failed_rules):
        errors.append("Output failed_rule_ids do not match failed rules")
    if sum(item.affected_records for item in output.affected_datasets) != state.total_failed_records:
        errors.append("Output affected record total does not match authoritative DQ metrics")

    banned = check_banned_phrases(output.summary, output.probable_root_cause, *output.recommended_actions)
    if banned:
        errors.append(f"Banned phrases present: {banned}")

    if errors:
        return apply_validation_retry(
            state,
            errors=errors,
            exhausted_warning="Validation retries exhausted; using structured fallback incident",
            invalid_warning="Incident validation failed; retrying incident draft",
        )

    get_audit_logger().log(
        BATCH_CONTROL_AUDIT_CASE_ID,
        "batch_control_validate_output",
        payload={
            "run_id": state.run_id,
            "execution_id": state.execution_id,
            "status": "valid",
        },
    )
    return state.model_copy(update={"validation_status": "valid"})
