from __future__ import annotations

import uuid
from unittest.mock import patch

from risk_intelligence_ai.contexts.forecast_explanation.domain.models import (
    DriverSummary,
    ForecastExplanationDraft,
)
from risk_intelligence_ai.contexts.forecast_explanation.graph.state import ForecastState
from risk_intelligence_ai.platform.db.repositories.forecast_repository import ForecastRepository


def test_forecast_graph_completes_and_persists_draft(forecast_graph, tmp_db):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = forecast_graph.invoke(
        ForecastState(
            forecast_run_id="forecast_run_daily_002",
            horizon="daily",
            thread_id=thread_id,
        ),
        config,
    )
    state = ForecastState.model_validate(result)

    assert state.forecast_run is not None
    assert state.output is not None
    assert state.validation_status == "valid"
    assert state.variance_summary
    assert state.narrative

    snapshot = forecast_graph.get_state(config)
    assert snapshot.next == ()

    draft = ForecastRepository(tmp_db["db_path"]).get_explanation_draft(
        "forecast_run_daily_002",
        "daily",
    )
    assert draft is not None
    assert draft["narrative"] == state.output.narrative


def test_forecast_graph_missing_run_sets_data_error(forecast_graph):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = forecast_graph.invoke(
        ForecastState(
            forecast_run_id="missing_run",
            horizon="daily",
            thread_id=thread_id,
        ),
        config,
    )
    state = ForecastState.model_validate(result)

    assert state.data_error is not None
    assert state.output is None


def test_forecast_graph_llm_failure_uses_fallback_numeric(forecast_graph, monkeypatch, tmp_db):
    monkeypatch.setenv("MAX_RETRIES", "0")
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    with patch(
        "risk_intelligence_ai.contexts.forecast_explanation.graph.nodes.explain_variance.run_explainer_agent",
        side_effect=RuntimeError("llm unavailable"),
    ):
        result = forecast_graph.invoke(
            ForecastState(
                forecast_run_id="forecast_run_daily_002",
                horizon="daily",
                thread_id=thread_id,
            ),
            config,
        )

    state = ForecastState.model_validate(result)

    assert state.use_fallback is True
    assert state.output is not None
    assert "fallback" in state.output.variance_summary.lower()

    draft = ForecastRepository(tmp_db["db_path"]).get_explanation_draft(
        "forecast_run_daily_002",
        "daily",
    )
    assert draft is not None
