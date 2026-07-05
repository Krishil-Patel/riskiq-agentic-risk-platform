from risk_intelligence_ai.contexts.reporting import memory as reporting_memory
from risk_intelligence_ai.contexts.reporting.graph.nodes._audit import REPORTING_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.reporting.graph.nodes._deps import (
    get_audit_logger,
    get_report_repository,
)
from risk_intelligence_ai.contexts.reporting.graph.state import ReportingState
from risk_intelligence_ai.platform.cognee.audit import remember_with_audit
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def persist_draft(state: ReportingState) -> ReportingState:
    if blocking_error(state):
        return state

    if state.review_status != "approved" or state.output is None:
        return state

    output = state.output.model_copy(update={"review_status": "approved"})

    try:
        get_report_repository().save_narrative_draft(
            state.report_id,
            output.model_dump(),
            updated_by=state.approver_id or "reporting-agent",
        )
        get_audit_logger().log(
            REPORTING_AUDIT_CASE_ID,
            "report_narrative_draft_persisted",
            actor_type="analyst",
            payload={
                "run_id": state.run_id,
                "report_id": state.report_id,
                "approver_id": state.approver_id,
                "review_status": output.review_status,
            },
        )
    except Exception as exc:
        return state.model_copy(update={"db_error": f"Failed to persist report narrative draft: {exc}"})

    updated = state.model_copy(update={"output": output})
    updated = remember_with_audit(
        updated,
        case_id=REPORTING_AUDIT_CASE_ID,
        run_id=state.run_id,
        remember_fn=lambda: reporting_memory.remember_report_outcome(updated),
        audit_event="reporting_memory_remembered",
        actor_type="analyst",
        warning_prefix="Cognee remember skipped",
        get_audit_logger=get_audit_logger,
        flush_case_id=REPORTING_AUDIT_CASE_ID,
    )

    return updated
