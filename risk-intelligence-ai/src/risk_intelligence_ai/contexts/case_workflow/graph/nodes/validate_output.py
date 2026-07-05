from risk_intelligence_ai.contexts.case_workflow.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error
from risk_intelligence_ai.shared.kernel.validation_retry import apply_validation_retry
from risk_intelligence_ai.shared.policies.no_determination import check_banned_phrases


def validate_output(state: WorkflowState) -> WorkflowState:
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
    banned = check_banned_phrases(state.output.coordination_summary)
    if banned:
        errors.append(f"Banned phrases present: {banned}")
    if not state.output.coordination_summary.strip():
        errors.append("Missing coordination summary")
    if state.routing_decision is None:
        errors.append("Missing routing decision")

    if errors:
        return apply_validation_retry(
            state,
            errors=errors,
            exhausted_warning="Validation retries exhausted; using fallback coordination summary",
        )

    get_audit_logger().log(
        state.case_id,
        "validate_output",
        payload={"run_id": state.run_id, "status": "valid"},
    )
    return state.model_copy(update={"validation_status": "valid"})
