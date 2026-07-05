from risk_intelligence_ai.contexts.reporting.graph.nodes._audit import REPORTING_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.reporting.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.reporting.graph.state import ReportingState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error
from risk_intelligence_ai.shared.kernel.validation_retry import apply_validation_retry
from risk_intelligence_ai.shared.policies.no_determination import check_banned_phrases
from risk_intelligence_ai.shared.policies.report_grounding import validate_report_output


def validate_output(state: ReportingState) -> ReportingState:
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

    banned = check_banned_phrases(state.output.narrative)
    if banned:
        errors.append(f"Banned phrases present: {banned}")

    errors.extend(
        validate_report_output(
            state.output,
            metrics=state.metrics,
            report_dataset=state.report_dataset or {},
        )
    )

    if errors:
        return apply_validation_retry(
            state,
            errors=errors,
            exhausted_warning="Validation retries exhausted; using figures-only fallback",
            invalid_warning="Output validation failed; retrying narrative generation",
        )

    get_audit_logger().log(
        REPORTING_AUDIT_CASE_ID,
        "validate_output",
        payload={
            "run_id": state.run_id,
            "report_id": state.report_id,
            "status": "valid",
        },
    )
    return state.model_copy(update={"validation_status": "valid"})
