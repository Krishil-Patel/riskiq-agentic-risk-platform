from __future__ import annotations

from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository
from risk_intelligence_ai.platform.db.repositories.template_repository import TemplateRepository
from risk_intelligence_ai.platform.graph.repository_deps import (
    get_audit_logger,
    get_case_repository,
    get_draft_repository,
    reset_repositories as _reset_base_repositories,
    set_repositories as _set_base_repositories,
)
from risk_intelligence_ai.platform.storage.protocols import CaseRepositoryProtocol, DraftRepositoryProtocol
from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger

_template_repository: TemplateRepository | None = None
_policy_repository: PolicyRepository | None = None


def get_template_repository() -> TemplateRepository:
    global _template_repository
    if _template_repository is None:
        _template_repository = TemplateRepository()
    return _template_repository


def get_policy_repository() -> PolicyRepository:
    global _policy_repository
    if _policy_repository is None:
        _policy_repository = PolicyRepository()
    return _policy_repository


def set_repositories(
    *,
    case_repository: CaseRepositoryProtocol | None = None,
    draft_repository: DraftRepositoryProtocol | None = None,
    template_repository: TemplateRepository | None = None,
    policy_repository: PolicyRepository | None = None,
    audit_logger: AuditLogger | None = None,
) -> None:
    global _template_repository, _policy_repository
    _set_base_repositories(
        case_repository=case_repository,
        draft_repository=draft_repository,
        audit_logger=audit_logger,
    )
    if template_repository is not None:
        _template_repository = template_repository
    if policy_repository is not None:
        _policy_repository = policy_repository


def reset_repositories() -> None:
    global _template_repository, _policy_repository
    _reset_base_repositories()
    _template_repository = None
    _policy_repository = None
