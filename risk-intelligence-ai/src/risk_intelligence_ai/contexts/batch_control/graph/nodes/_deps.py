from __future__ import annotations

from risk_intelligence_ai.platform.db.repositories.batch_control_repository import BatchControlRepository
from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository
from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger

_batch_control_repository: BatchControlRepository | None = None
_policy_repository: PolicyRepository | None = None
_audit_logger: AuditLogger | None = None


def get_batch_control_repository() -> BatchControlRepository:
    global _batch_control_repository
    if _batch_control_repository is None:
        _batch_control_repository = BatchControlRepository()
    return _batch_control_repository


def get_policy_repository() -> PolicyRepository:
    global _policy_repository
    if _policy_repository is None:
        _policy_repository = PolicyRepository()
    return _policy_repository


def get_audit_logger() -> AuditLogger:
    global _audit_logger
    if _audit_logger is None:
        raise RuntimeError("AuditLogger not configured")
    return _audit_logger


def set_repositories(
    *,
    batch_control_repository: BatchControlRepository | None = None,
    policy_repository: PolicyRepository | None = None,
    audit_logger: AuditLogger | None = None,
) -> None:
    global _batch_control_repository, _policy_repository, _audit_logger
    if batch_control_repository is not None:
        _batch_control_repository = batch_control_repository
    if policy_repository is not None:
        _policy_repository = policy_repository
    if audit_logger is not None:
        _audit_logger = audit_logger


def reset_repositories() -> None:
    global _batch_control_repository, _policy_repository, _audit_logger
    _batch_control_repository = None
    _policy_repository = None
    _audit_logger = None
