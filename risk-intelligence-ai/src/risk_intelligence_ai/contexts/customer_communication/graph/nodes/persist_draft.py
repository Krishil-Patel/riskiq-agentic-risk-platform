from risk_intelligence_ai.contexts.customer_communication import memory as comm_memory
from risk_intelligence_ai.contexts.customer_communication.graph.nodes._deps import (
    get_audit_logger,
    get_draft_repository,
)
from risk_intelligence_ai.contexts.customer_communication.graph.state import CustomerCommState
from risk_intelligence_ai.platform.cognee.audit import remember_with_audit
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def persist_draft(state: CustomerCommState) -> CustomerCommState:
    if blocking_error(state):
        return state

    if state.review_status != "approved" or state.output is None:
        return state

    output = state.output.model_copy(update={"review_status": "approved"})

    try:
        get_draft_repository().save_customer_comm_draft(
            state.case_id,
            output.model_dump(),
            updated_by=state.approver_id or "customer-comm-agent",
        )
        get_audit_logger().log(
            state.case_id,
            "customer_comm_draft_persisted",
            actor_type="analyst",
            payload={
                "run_id": state.run_id,
                "template_id": output.template_id,
                "approver_id": state.approver_id,
                "review_status": output.review_status,
            },
        )
    except Exception as exc:
        return state.model_copy(update={"db_error": f"Failed to persist customer communication draft: {exc}"})

    updated = state.model_copy(update={"output": output})
    updated = remember_with_audit(
        updated,
        case_id=state.case_id,
        run_id=state.run_id,
        remember_fn=lambda: comm_memory.remember_communication_outcome(updated),
        audit_event="customer_comm_memory_remembered",
        actor_type="analyst",
        warning_prefix="Cognee remember skipped",
        get_audit_logger=get_audit_logger,
        flush_case_id=state.case_id,
    )

    return updated
