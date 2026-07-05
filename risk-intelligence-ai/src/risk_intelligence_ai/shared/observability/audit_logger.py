from __future__ import annotations

from typing import Any


class AuditLogger:
    def __init__(self, repository: Any | None = None) -> None:
        if repository is None:
            from risk_intelligence_ai.platform.storage.factory import create_audit_repository

            repository = create_audit_repository()
        self._repository = repository

    def log(
        self,
        case_id: str,
        action: str,
        *,
        actor_type: str = "system",
        actor_id: str | None = None,
        payload: dict | None = None,
    ) -> str:
        return self._repository.log_activity(
            case_id,
            action,
            actor_type=actor_type,
            actor_id=actor_id,
            payload=payload,
        )

    def flush(self, case_id: str) -> None:
        flush = getattr(self._repository, "flush", None)
        if callable(flush):
            flush(case_id)
