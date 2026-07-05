from __future__ import annotations

import os
from typing import TypeVar

from risk_intelligence_ai.shared.kernel.diagnostics import AgentDiagnostics, append_warning, max_retries

StateT = TypeVar("StateT", bound=AgentDiagnostics)


def apply_validation_retry(
    state: StateT,
    *,
    errors: list[str],
    exhausted_warning: str,
    invalid_warning: str | None = None,
) -> StateT:
    new_retry = state.retry_count + 1
    if new_retry > max_retries():
        return state.model_copy(
            update={
                "validation_status": "fallback",
                "retry_count": new_retry,
                "validation_errors": [*state.validation_errors, *errors],
                "use_fallback": True,
                "warnings": append_warning(state.warnings, exhausted_warning),
            }
        )

    update: dict = {
        "validation_status": "invalid",
        "retry_count": new_retry,
        "validation_errors": [*state.validation_errors, *errors],
    }
    if invalid_warning is not None:
        update["warnings"] = append_warning(state.warnings, invalid_warning)
    return state.model_copy(update=update)
