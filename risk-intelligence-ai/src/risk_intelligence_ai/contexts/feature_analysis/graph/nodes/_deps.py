from __future__ import annotations

from risk_intelligence_ai.platform.db.repositories.feature_repository import FeatureRepository
from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository
from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger

_feature_repository: FeatureRepository | None = None
_policy_repository: PolicyRepository | None = None
_audit_logger: AuditLogger | None = None


def get_feature_repository() -> FeatureRepository:
    global _feature_repository
    if _feature_repository is None:
        _feature_repository = FeatureRepository()
    return _feature_repository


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
    feature_repository: FeatureRepository | None = None,
    policy_repository: PolicyRepository | None = None,
    audit_logger: AuditLogger | None = None,
) -> None:
    global _feature_repository, _policy_repository, _audit_logger
    if feature_repository is not None:
        _feature_repository = feature_repository
    if policy_repository is not None:
        _policy_repository = policy_repository
    if audit_logger is not None:
        _audit_logger = audit_logger


def reset_repositories() -> None:
    global _feature_repository, _policy_repository, _audit_logger
    _feature_repository = None
    _policy_repository = None
    _audit_logger = None
