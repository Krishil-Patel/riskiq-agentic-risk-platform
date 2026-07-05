from __future__ import annotations

from unittest.mock import patch

from risk_intelligence_ai.contexts.forecast_explanation import memory as forecast_memory
from risk_intelligence_ai.contexts.forecast_explanation.domain.models import (
    DriverAttribution,
    ForecastActual,
    ForecastExplanationOutput,
    ForecastPoint,
    ForecastRun,
    VarianceRow,
)
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes.load_actuals import load_actuals
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes.persist_draft import persist_draft
from risk_intelligence_ai.contexts.forecast_explanation.graph.state import ForecastState
from risk_intelligence_ai.contexts.forecast_explanation.prompts.variance import build_variance_messages


def _sample_forecast_run() -> ForecastRun:
    return ForecastRun(
        forecast_run_id="forecast_run_daily_002",
        batch_execution_id="batch_2025-06-18",
        horizon="daily",
        metric="txn_count",
        unit="count",
        produced_at="2025-06-18T08:00:00Z",
        status="reconciled",
    )


def _sample_state(*, validation_status: str = "valid") -> ForecastState:
    return ForecastState(
        forecast_run_id="forecast_run_daily_002",
        horizon="daily",
        validation_status=validation_status,
        forecast_run=_sample_forecast_run(),
        forecast=[ForecastPoint(period="2025-06-18", forecast_value=12400)],
        actuals=[
            ForecastActual(
                period="2025-06-18",
                actual_value=11850,
                reconciliation_status="reconciled",
            )
        ],
        drivers=[
            DriverAttribution(
                driver_id="driver_weekend_effect",
                driver_name="Weekend effect",
                attributed_variance=-350.0,
                attribution_pct=0.55,
                rank=1,
            )
        ],
        output=ForecastExplanationOutput(
            forecast_run_id="forecast_run_daily_002",
            horizon="daily",
            metric="txn_count",
            unit="count",
            batch_execution_id="batch_2025-06-18",
            drivers=[],
            seasonality_notes="Weekend dip expected.",
            variance_summary="Actuals trailed forecast by 550 transactions.",
            narrative="Weekend volume was softer than modeled.",
            variance_table=[
                VarianceRow(
                    period="2025-06-18",
                    forecast=12400,
                    actual=11850,
                    residual=-550,
                    pct_variance=-4.44,
                )
            ],
        ),
    )


def test_build_recall_query_includes_metric_and_batch():
    query = forecast_memory._build_recall_query(forecast_run=_sample_forecast_run())
    assert "forecast_run_id=forecast_run_daily_002" in query
    assert "metric=txn_count" in query
    assert "batch_execution_id=batch_2025-06-18" in query


def test_build_variance_messages_includes_memory_section():
    messages = build_variance_messages(
        forecast_run_id="forecast_run_daily_002",
        horizon="daily",
        metric="txn_count",
        unit="count",
        batch_execution_id="batch_2025-06-18",
        residuals=[],
        drivers=[],
        memory_context="Prior run showed weekend softness.",
    )
    content = messages[0].content
    assert "Prior forecast explanation context" in content
    assert "Prior run showed weekend softness." in content
    assert "non-citable" in content


def test_recall_prior_explanations_uses_configured_dataset(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "true")
    monkeypatch.setenv("COGNEE_FORECAST_DATASET", "forecast_explanation")

    async def fake_recall(*, query: str, top_k: int, dataset_name: str):
        assert dataset_name == "forecast_explanation"
        assert "txn_count" in query
        return [{"text": "Prior forecast explanation context."}]

    with patch(
        "risk_intelligence_ai.platform.cognee.memory._recall_async",
        side_effect=fake_recall,
    ):
        recalled = forecast_memory.recall_prior_explanations(
            forecast_run_id="forecast_run_daily_002",
            forecast_run=_sample_forecast_run(),
        )

    assert recalled == "Prior forecast explanation context."


def test_load_actuals_skips_memory_when_disabled(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "false")
    state = _sample_state()
    updated = load_actuals(state)
    assert updated.memory_context is None


def test_load_actuals_injects_memory_context(monkeypatch, tmp_db):
    from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._deps import (
        reset_repositories,
        set_repositories,
    )
    from risk_intelligence_ai.platform.db.repositories.audit_repository import AuditRepository
    from risk_intelligence_ai.platform.db.repositories.forecast_repository import ForecastRepository
    from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger

    monkeypatch.setenv("COGNEE_ENABLED", "true")
    set_repositories(
        forecast_repository=ForecastRepository(tmp_db["db_path"]),
        audit_logger=AuditLogger(AuditRepository(tmp_db["db_path"])),
    )

    state = ForecastState(
        forecast_run_id="forecast_run_daily_002",
        horizon="daily",
        forecast_run=_sample_forecast_run(),
        forecast=[ForecastPoint(period="2025-06-18", forecast_value=12400)],
    )

    with patch(
        "risk_intelligence_ai.contexts.forecast_explanation.graph.nodes.load_actuals.forecast_memory.recall_prior_explanations",
        return_value="Similar weekend variance run.",
    ):
        updated = load_actuals(state)

    assert updated.memory_context == "Similar weekend variance run."
    reset_repositories()


def test_remember_explanation_outcome_calls_cognee(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "true")

    with patch(
        "risk_intelligence_ai.contexts.forecast_explanation.memory.cognee_memory.remember_text"
    ) as remember_text:
        forecast_memory.remember_explanation_outcome(_sample_state())

    remember_text.assert_called_once()
    assert "completed_forecast_explanation_reference" in remember_text.call_args.kwargs["text"]


def test_persist_draft_remembers_on_success(monkeypatch, tmp_path):
    from risk_intelligence_ai.app.bootstrap import reset_bootstrap
    from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._deps import (
        reset_repositories,
        set_repositories,
    )
    from risk_intelligence_ai.platform.db.repositories.audit_repository import AuditRepository
    from risk_intelligence_ai.platform.db.repositories.forecast_repository import ForecastRepository
    from risk_intelligence_ai.platform.db.session import init_db, seed_db
    from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger

    monkeypatch.setenv("COGNEE_ENABLED", "true")
    db_path = tmp_path / "case.db"
    init_db(db_path)
    seed_db(db_path)
    forecast_repo = ForecastRepository(db_path)
    set_repositories(
        forecast_repository=forecast_repo,
        audit_logger=AuditLogger(AuditRepository(db_path)),
    )
    reset_bootstrap()

    with patch(
        "risk_intelligence_ai.contexts.forecast_explanation.graph.nodes.persist_draft.forecast_memory.remember_explanation_outcome"
    ) as remember_outcome:
        updated = persist_draft(_sample_state())

    assert updated.db_error is None
    remember_outcome.assert_called_once()
    assert forecast_repo.get_explanation_draft("forecast_run_daily_002", "daily") is not None

    reset_repositories()
    reset_bootstrap()


def test_persist_draft_skips_when_validation_invalid(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "true")

    with patch(
        "risk_intelligence_ai.contexts.forecast_explanation.graph.nodes.persist_draft.forecast_memory.remember_explanation_outcome"
    ) as remember_outcome:
        updated = persist_draft(_sample_state(validation_status="invalid"))

    assert updated.validation_status == "invalid"
    remember_outcome.assert_not_called()
