from __future__ import annotations

from risk_intelligence_ai.platform.db.repositories.feature_repository import FeatureRepository
from risk_intelligence_ai.platform.db.repositories.model_repository import ModelRepository
from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository
from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger

_model_repository: ModelRepository | None = None
_feature_repository: FeatureRepository | None = None
_policy_repository: PolicyRepository | None = None
_audit_logger: AuditLogger | None = None


def get_model_repository() -> ModelRepository:
    global _model_repository
    if _model_repository is None:
        _model_repository = ModelRepository()
    return _model_repository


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
    model_repository: ModelRepository | None = None,
    feature_repository: FeatureRepository | None = None,
    policy_repository: PolicyRepository | None = None,
    audit_logger: AuditLogger | None = None,
) -> None:
    global _model_repository, _feature_repository, _policy_repository, _audit_logger
    if model_repository is not None:
        _model_repository = model_repository
    if feature_repository is not None:
        _feature_repository = feature_repository
    if policy_repository is not None:
        _policy_repository = policy_repository
    if audit_logger is not None:
        _audit_logger = audit_logger


def reset_repositories() -> None:
    global _model_repository, _feature_repository, _policy_repository, _audit_logger
    _model_repository = None
    _feature_repository = None
    _policy_repository = None
    _audit_logger = None
