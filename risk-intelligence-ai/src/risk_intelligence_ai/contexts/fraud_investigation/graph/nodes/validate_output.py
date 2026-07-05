from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.fraud_investigation.graph.state import FraudState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error
from risk_intelligence_ai.shared.kernel.validation_retry import apply_validation_retry
from risk_intelligence_ai.shared.policies.citation_validator import validate_citations
from risk_intelligence_ai.shared.policies.no_determination import check_banned_phrases


def validate_output(state: FraudState) -> FraudState:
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

    if not state.evidence:
        return state

    evidence_ids = {item.id for item in state.evidence}
    errors: list[str] = []

    banned = check_banned_phrases(
        state.summary or "",
        state.draft_narrative or "",
    )
    if banned:
        errors.append(f"Banned phrases present: {banned}")

    missing = validate_citations(state.contributing_factors, evidence_ids)
    if missing:
        errors.append(f"Missing evidence citations: {missing}")

    if not state.output.summary:
        errors.append("Missing summary")
    if not state.output.contributing_factors:
        errors.append("Missing contributing factors")

    if errors:
        return apply_validation_retry(
            state,
            errors=errors,
            exhausted_warning="Validation retries exhausted; using fallback evidence bundle",
            invalid_warning="Output validation failed; retrying narrative generation",
        )

    get_audit_logger().log(
        state.case_id,
        "validate_output",
        payload={"run_id": state.run_id, "status": "valid"},
    )
    return state.model_copy(update={"validation_status": "valid"})
