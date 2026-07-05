from __future__ import annotations

from collections.abc import Callable
from typing import Any, TypeVar

from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error
from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger

StateT = TypeVar("StateT")


def persist_pending_draft(
    state: StateT,
    *,
    get_audit_logger: Callable[[], AuditLogger],
    save_fn: Callable[[str, dict], None],
    audit_event: str,
    updated_by: str,
) -> StateT:
    if blocking_error(state):
        return state

    if state.output is None or state.validation_status not in {"valid", "fallback"}:
        return state

    output = state.output.model_copy(update={"review_status": "pending_analyst_review"})

    try:
        save_fn(state.case_id, output.model_dump(), updated_by=updated_by)
        get_audit_logger().log(
            state.case_id,
            audit_event,
            actor_type="workflow-agent",
            payload={
                "run_id": state.run_id,
                "review_status": output.review_status,
            },
        )
    except Exception as exc:
        return state.model_copy(update={"db_error": f"Failed to persist draft: {exc}"})

    get_audit_logger().flush(state.case_id)
    return state.model_copy(
        update={
            "review_status": "pending_analyst_review",
            "output": output,
        }
    )
