import os
import uuid
from typing import Literal

from pydantic import BaseModel, Field

import risk_intelligence_ai.app.settings  # noqa: F401 — load .env

ReviewStatus = Literal["pending_analyst_review", "approved", "rejected", "not_required"]
ValidationStatus = Literal["pending", "valid", "invalid", "fallback"]

DEFAULT_PROMPT_VERSION = "v1"


def _default_model_name() -> str:
    return os.environ.get("DEFAULT_MODEL_NAME", "")


def max_retries() -> int:
    raw = os.environ.get("MAX_RETRIES", "0").strip()
    try:
        return max(0, int(raw))
    except ValueError:
        return 0


class AgentDiagnostics(BaseModel):
    fatal_error: str | None = None
    data_error: str | None = None
    db_error: str | None = None
    llm_error: str | None = None
    validation_errors: list[str] = Field(default_factory=list)
    validation_status: ValidationStatus = "pending"
    warnings: list[str] = Field(default_factory=list)
    retry_count: int = 0
    use_fallback: bool = False
    run_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    model_name: str = Field(default_factory=_default_model_name)
    prompt_version: str = DEFAULT_PROMPT_VERSION


def blocking_error(state: AgentDiagnostics) -> str | None:
    return state.fatal_error or state.data_error or state.db_error


def append_warning(warnings: list[str], message: str) -> list[str]:
    result = list(warnings)
    if message not in result:
        result.append(message)
    return result


def diagnostic_messages(state: AgentDiagnostics) -> list[str]:
    msgs: list[str] = []
    for field in ("fatal_error", "data_error", "db_error", "llm_error"):
        value = getattr(state, field)
        if value:
            msgs.append(value)
    msgs.extend(state.validation_errors)
    msgs.extend(state.warnings)
    return msgs
