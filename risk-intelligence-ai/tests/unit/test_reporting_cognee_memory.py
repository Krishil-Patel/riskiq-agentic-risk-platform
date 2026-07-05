from __future__ import annotations

from unittest.mock import patch

from risk_intelligence_ai.contexts.reporting import memory as reporting_memory
from risk_intelligence_ai.contexts.reporting.domain.models import KeyMovement, ReportNarrativeOutput
from risk_intelligence_ai.contexts.reporting.graph.nodes.load_report_data import load_report_data
from risk_intelligence_ai.contexts.reporting.graph.nodes.persist_draft import persist_draft
from risk_intelligence_ai.contexts.reporting.graph.state import ReportingState
from risk_intelligence_ai.contexts.reporting.prompts.narrative import build_narrative_messages


def _sample_state(*, review_status: str | None = None) -> ReportingState:
    return ReportingState(
        report_id="forecast_run_daily_002:daily",
        period="2025-06-18",
        report_dataset={
            "metric": "txn_count",
            "horizon": "daily",
            "batch_execution_id": "batch_2025-06-18",
            "period": "2025-06-18",
            "forecast_points": [],
            "drivers": [],
            "aggregates": {},
        },
        review_status=review_status,  # type: ignore[arg-type]
        output=ReportNarrativeOutput(
            report_id="forecast_run_daily_002:daily",
            period="2025-06-18",
            narrative="Volume softened versus forecast.",
            key_movements=[
                KeyMovement(
                    metric_id="txn_count",
                    direction="down",
                    magnitude="moderate",
                    period="2025-06-18",
                    narrative="Weekend softness",
                )
            ],
            cited_datasets=["forecast_run_daily_002"],
            review_status="approved",
        ),
    )


def test_build_recall_query_includes_report_id():
    query = reporting_memory._build_recall_query(
        report_id="forecast_run_daily_002:daily",
        metric="txn_count",
        horizon="daily",
        batch_execution_id="batch_2025-06-18",
    )
    assert "report_id=forecast_run_daily_002:daily" in query
    assert "metric=txn_count" in query


def test_build_narrative_messages_includes_memory_section():
    state = _sample_state()
    state = state.model_copy(update={"memory_context": "Prior report highlighted promo lift."})
    content = build_narrative_messages(state)[0].content
    assert "Prior reporting narrative context" in content
    assert "Prior report highlighted promo lift." in content


def test_load_report_data_injects_memory_context(monkeypatch, tmp_db):
    from risk_intelligence_ai.contexts.reporting.graph.nodes._deps import (
        reset_repositories,
        set_repositories,
    )
    from risk_intelligence_ai.platform.db.repositories.audit_repository import AuditRepository
    from risk_intelligence_ai.platform.db.repositories.report_repository import ReportRepository
    from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger

    monkeypatch.setenv("COGNEE_ENABLED", "true")
    monkeypatch.setenv("COGNEE_REPORTING_DATASET", "reporting_narrative")
    set_repositories(
        report_repository=ReportRepository(tmp_db["db_path"]),
        audit_logger=AuditLogger(AuditRepository(tmp_db["db_path"])),
    )

    with (
        patch(
            "risk_intelligence_ai.contexts.reporting.graph.nodes.load_report_data.load_report_context",
            return_value=type(
                "Ctx",
                (),
                {
                    "report_dataset": {
                        "metric": "txn_count",
                        "horizon": "daily",
                        "batch_execution_id": "batch_2025-06-18",
                        "period": "2025-06-18",
                        "forecast_points": [],
                        "drivers": [],
                        "aggregates": {},
                    },
                    "metric_definitions": [],
                },
            )(),
        ),
        patch(
            "risk_intelligence_ai.contexts.reporting.graph.nodes.load_report_data.reporting_memory.recall_prior_reports",
            return_value="Prior reporting narrative.",
        ),
    ):
        updated = load_report_data(ReportingState(report_id="forecast_run_daily_002:daily"))

    assert updated.memory_context == "Prior reporting narrative."
    reset_repositories()


def test_persist_draft_remembers_on_approve(monkeypatch, tmp_path):
    from risk_intelligence_ai.app.bootstrap import reset_bootstrap
    from risk_intelligence_ai.contexts.reporting.graph.nodes._deps import (
        reset_repositories,
        set_repositories,
    )
    from risk_intelligence_ai.platform.db.repositories.audit_repository import AuditRepository
    from risk_intelligence_ai.platform.db.repositories.report_repository import ReportRepository
    from risk_intelligence_ai.platform.db.session import init_db, seed_db
    from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger

    monkeypatch.setenv("COGNEE_ENABLED", "true")
    db_path = tmp_path / "case.db"
    init_db(db_path)
    seed_db(db_path)
    report_repo = ReportRepository(db_path)
    set_repositories(
        report_repository=report_repo,
        audit_logger=AuditLogger(AuditRepository(db_path)),
    )
    reset_bootstrap()

    state = _sample_state(review_status="approved")

    with patch(
        "risk_intelligence_ai.contexts.reporting.graph.nodes.persist_draft.reporting_memory.remember_report_outcome"
    ) as remember_outcome:
        updated = persist_draft(state)

    assert updated.db_error is None
    remember_outcome.assert_called_once()
    assert updated.output is not None
    assert updated.output.review_status == "approved"

    reset_repositories()
    reset_bootstrap()
