from __future__ import annotations

from risk_intelligence_ai.contexts.batch_control.graph.nodes._audit import BATCH_CONTROL_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.batch_control.graph.nodes._deps import (
    get_audit_logger,
    get_batch_control_repository,
)
from risk_intelligence_ai.contexts.batch_control.graph.state import BatchControlState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def persist_draft(state: BatchControlState) -> BatchControlState:
    if blocking_error(state):
        return state

    if state.review_status != "approved" or state.output is None:
        return state

    output = state.output.model_copy(update={"review_status": "approved"})

    try:
        get_batch_control_repository().save_incident_draft(
            state.execution_id,
            output.model_dump(),
            updated_by=state.approver_id or "batch-control-agent",
        )
        get_audit_logger().log(
            BATCH_CONTROL_AUDIT_CASE_ID,
            "batch_incident_draft_persisted",
            actor_type="analyst",
            payload={
                "run_id": state.run_id,
                "execution_id": state.execution_id,
                "approver_id": state.approver_id,
                "review_status": output.review_status,
            },
        )
    except Exception as exc:
        return state.model_copy(update={"db_error": f"Failed to persist batch incident draft: {exc}"})

    return state.model_copy(update={"output": output})
