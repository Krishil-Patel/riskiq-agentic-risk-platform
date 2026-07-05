import pytest

from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._deps import (
    reset_repositories,
    set_repositories,
)
from risk_intelligence_ai.contexts.forecast_explanation.tools.registry import (
    load_actuals_context,
    load_forecast_context,
)
from risk_intelligence_ai.platform.db.repositories.forecast_repository import ForecastRepository
from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger
from risk_intelligence_ai.platform.db.repositories.audit_repository import AuditRepository


@pytest.fixture(autouse=True)
def _wire_forecast_tools(tmp_db):
    reset_repositories()
    set_repositories(
        forecast_repository=ForecastRepository(tmp_db["db_path"]),
        audit_logger=AuditLogger(AuditRepository(tmp_db["db_path"])),
    )
    yield
    reset_repositories()


def test_load_forecast_context_returns_seeded_run(tmp_db):
    forecast_run, points = load_forecast_context(
        "forecast_run_daily_002",
        horizon="daily",
    )

    assert forecast_run.metric == "txn_count"
    assert len(points) == 3
    assert points[-1].forecast_value == 12400


def test_load_actuals_context_returns_reconciled_actuals_and_drivers(tmp_db):
    actuals, drivers = load_actuals_context("forecast_run_daily_002")

    assert all(item.reconciliation_status == "reconciled" for item in actuals)
    assert drivers[0].driver_id == "drv_web_channel"
