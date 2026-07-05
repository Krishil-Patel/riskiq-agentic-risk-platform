from __future__ import annotations

from collections.abc import Callable
from typing import Protocol, Self, TypeVar

from pydantic import BaseModel, ValidationError

from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger


class CaseLoadState(Protocol):
    case_id: str
    run_id: str
    fatal_error: str | None
    data_error: str | None
    db_error: str | None

    def model_copy(self, *, update: dict[str, object], deep: bool = False) -> Self: ...


StateT = TypeVar("StateT", bound=CaseLoadState)


def load_case_into_state(
    state: StateT,
    *,
    fetch_case: Callable[[str], dict],
    case_model: type[BaseModel],
    audit_event: str,
    load_error_prefix: str,
    get_audit_logger: Callable[[], AuditLogger],
) -> StateT:
    if state.fatal_error or state.data_error or state.db_error:
        return state

    try:
        case = case_model.model_validate(fetch_case(state.case_id))
    except ValidationError as exc:
        return state.model_copy(update={"data_error": f"Case validation failed: {exc}"})
    except ValueError as exc:
        return state.model_copy(update={"data_error": str(exc)})
    except Exception as exc:
        return state.model_copy(update={"fatal_error": f"{load_error_prefix}: {exc}"})

    get_audit_logger().log(
        state.case_id,
        audit_event,
        payload={"run_id": state.run_id, "status": "loaded"},
    )
    return state.model_copy(update={"case": case})
