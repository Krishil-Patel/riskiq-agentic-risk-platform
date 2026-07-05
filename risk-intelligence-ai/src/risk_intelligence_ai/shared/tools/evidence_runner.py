from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger


def run_ordered_evidence_tools(
    case: Any,
    *,
    order: tuple[str, ...],
    impls: dict[str, Callable[[Any], Any | None]],
    is_allowed: Callable[[str], bool],
    audit_logger: AuditLogger | None = None,
) -> list[Any]:
    results: list[Any] = []
    for name in order:
        if not is_allowed(name):
            continue
        item = impls[name](case)
        if audit_logger is not None:
            audit_logger.log(
                case.case_id,
                "evidence_tool",
                payload={"tool": name, "found": item is not None},
            )
        if item is not None:
            results.append(item)
    return results
