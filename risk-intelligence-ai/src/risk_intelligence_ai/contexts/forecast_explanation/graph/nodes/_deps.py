from __future__ import annotations

from pathlib import Path

from risk_intelligence_ai.platform.db.repositories.forecast_repository import ForecastRepository
from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository
from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger

_forecast_repository: ForecastRepository | None = None
_policy_repository: PolicyRepository | None = None
_audit_logger: AuditLogger | None = None


def get_forecast_repository() -> ForecastRepository:
    global _forecast_repository
    if _forecast_repository is None:
        _forecast_repository = ForecastRepository()
    return _forecast_repository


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
    forecast_repository: ForecastRepository | None = None,
    policy_repository: PolicyRepository | None = None,
    audit_logger: AuditLogger | None = None,
) -> None:
    global _forecast_repository, _policy_repository, _audit_logger
    if forecast_repository is not None:
        _forecast_repository = forecast_repository
    if policy_repository is not None:
        _policy_repository = policy_repository
    if audit_logger is not None:
        _audit_logger = audit_logger


def reset_repositories() -> None:
    global _forecast_repository, _policy_repository, _audit_logger
    _forecast_repository = None
    _policy_repository = None
    _audit_logger = None
