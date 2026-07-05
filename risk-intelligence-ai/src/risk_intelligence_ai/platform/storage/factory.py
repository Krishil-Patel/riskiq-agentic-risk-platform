from __future__ import annotations

from pathlib import Path
from typing import Any

from risk_intelligence_ai.platform.db.repositories.audit_repository import AuditRepository
from risk_intelligence_ai.platform.db.repositories.batch_control_repository import BatchControlRepository
from risk_intelligence_ai.platform.db.repositories.case_repository import CaseRepository
from risk_intelligence_ai.platform.db.repositories.draft_repository import DraftRepository
from risk_intelligence_ai.platform.db.repositories.feature_repository import FeatureRepository
from risk_intelligence_ai.platform.db.repositories.forecast_repository import ForecastRepository
from risk_intelligence_ai.platform.db.repositories.model_repository import ModelRepository
from risk_intelligence_ai.platform.db.repositories.report_repository import ReportRepository


def create_case_repository(db_path: Path | None = None) -> Any:
    return CaseRepository(db_path)


def create_draft_repository(db_path: Path | None = None) -> Any:
    return DraftRepository(db_path)


def create_audit_repository(db_path: Path | None = None) -> Any:
    return AuditRepository(db_path)


def create_forecast_repository(db_path: Path | None = None) -> Any:
    return ForecastRepository(db_path)


def create_report_repository(db_path: Path | None = None) -> Any:
    return ReportRepository(db_path)


def create_batch_control_repository(db_path: Path | None = None) -> Any:
    return BatchControlRepository(db_path)


def create_feature_repository(db_path: Path | None = None) -> Any:
    return FeatureRepository(db_path)


def create_model_repository(db_path: Path | None = None) -> Any:
    return ModelRepository(db_path)
