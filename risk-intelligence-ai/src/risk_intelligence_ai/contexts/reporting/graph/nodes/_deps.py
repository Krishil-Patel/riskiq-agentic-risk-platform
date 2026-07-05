from __future__ import annotations

from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository
from risk_intelligence_ai.platform.db.repositories.report_repository import ReportRepository
from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger

_report_repository: ReportRepository | None = None
_policy_repository: PolicyRepository | None = None
_audit_logger: AuditLogger | None = None


def get_report_repository() -> ReportRepository:
    global _report_repository
    if _report_repository is None:
        _report_repository = ReportRepository()
    return _report_repository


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
    report_repository: ReportRepository | None = None,
    policy_repository: PolicyRepository | None = None,
    audit_logger: AuditLogger | None = None,
) -> None:
    global _report_repository, _policy_repository, _audit_logger
    if report_repository is not None:
        _report_repository = report_repository
    if policy_repository is not None:
        _policy_repository = policy_repository
    if audit_logger is not None:
        _audit_logger = audit_logger


def reset_repositories() -> None:
    global _report_repository, _policy_repository, _audit_logger
    _report_repository = None
    _policy_repository = None
    _audit_logger = None
