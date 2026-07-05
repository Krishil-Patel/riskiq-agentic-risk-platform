from __future__ import annotations

from risk_intelligence_ai.platform.storage.factory import (
    create_audit_repository,
    create_case_repository,
    create_draft_repository,
)
from risk_intelligence_ai.platform.storage.protocols import (
    CaseRepositoryProtocol,
    DraftRepositoryProtocol,
)
from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger

_case_repository: CaseRepositoryProtocol | None = None
_draft_repository: DraftRepositoryProtocol | None = None
_audit_logger: AuditLogger | None = None


def get_case_repository() -> CaseRepositoryProtocol:
    global _case_repository
    if _case_repository is None:
        _case_repository = create_case_repository()
    return _case_repository


def get_draft_repository() -> DraftRepositoryProtocol:
    global _draft_repository
    if _draft_repository is None:
        _draft_repository = create_draft_repository()
    return _draft_repository


def get_audit_logger() -> AuditLogger:
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger(create_audit_repository())
    return _audit_logger


def set_repositories(
    *,
    case_repository: CaseRepositoryProtocol | None = None,
    draft_repository: DraftRepositoryProtocol | None = None,
    audit_logger: AuditLogger | None = None,
) -> None:
    global _case_repository, _draft_repository, _audit_logger
    if case_repository is not None:
        _case_repository = case_repository
    if draft_repository is not None:
        _draft_repository = draft_repository
    if audit_logger is not None:
        _audit_logger = audit_logger


def reset_repositories() -> None:
    global _case_repository, _draft_repository, _audit_logger
    _case_repository = None
    _draft_repository = None
    _audit_logger = None
