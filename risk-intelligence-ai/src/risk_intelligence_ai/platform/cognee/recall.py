from __future__ import annotations

from collections.abc import Callable
from typing import TypeVar

from risk_intelligence_ai.shared.kernel.diagnostics import append_warning
from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger

StateT = TypeVar("StateT")


def attach_memory_context(
    state: StateT,
    *,
    updated: StateT,
    recall_fn: Callable[[], str | None],
    audit_event: str,
    warning_prefix: str,
    get_audit_logger: Callable[[], AuditLogger],
    audit_case_id: str | None = None,
) -> StateT:
    resolved_case_id = audit_case_id or getattr(state, "case_id", None)
    if resolved_case_id is None:
        raise ValueError("audit_case_id is required when state has no case_id")

    try:
        memory_context = recall_fn()
    except Exception as exc:
        get_audit_logger().log(
            resolved_case_id,
            audit_event,
            payload={"run_id": state.run_id, "status": "error", "error": str(exc)},
        )
        return updated.model_copy(
            update={
                "warnings": append_warning(updated.warnings, f"{warning_prefix}: {exc}"),
            }
        )

    get_audit_logger().log(
        resolved_case_id,
        audit_event,
        payload={
            "run_id": state.run_id,
            "status": "ok",
            "result_count": 1 if memory_context else 0,
        },
    )
    return updated.model_copy(update={"memory_context": memory_context})
