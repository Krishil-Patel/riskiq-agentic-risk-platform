from __future__ import annotations

from risk_intelligence_ai.contexts.model_validation.graph.nodes._audit import MODEL_VALIDATION_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.model_validation.graph.nodes._deps import get_audit_logger, get_model_repository
from risk_intelligence_ai.contexts.model_validation.graph.state import ModelValidationState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def persist_draft(state: ModelValidationState) -> ModelValidationState:
    if blocking_error(state):
        return state
    if state.review_status != "approved" or state.output is None or state.experiment_id is None:
        return state
    output = state.output.model_copy(update={"review_status": "approved"})
    try:
        get_model_repository().save_validation_draft(
            state.model_version,
            state.experiment_id,
            output.model_dump(),
            updated_by=state.approver_id or "model-validation-agent",
        )
        get_audit_logger().log(
            MODEL_VALIDATION_AUDIT_CASE_ID,
            "model_validation_draft_persisted",
            actor_type="analyst",
            payload={
                "run_id": state.run_id,
                "model_version": state.model_version,
                "experiment_id": state.experiment_id,
                "approver_id": state.approver_id,
                "review_status": output.review_status,
            },
        )
    except Exception as exc:
        return state.model_copy(update={"db_error": f"Failed to persist model validation draft: {exc}"})
    return state.model_copy(update={"output": output})
