from __future__ import annotations

from risk_intelligence_ai.platform.db.repositories.case_repository import CaseRepository
from risk_intelligence_ai.platform.db.repositories.draft_repository import DraftRepository
from risk_intelligence_ai.platform.storage import factory


def test_factory_returns_sqlite_repositories():
    assert isinstance(factory.create_case_repository(), CaseRepository)
    assert isinstance(factory.create_draft_repository(), DraftRepository)
