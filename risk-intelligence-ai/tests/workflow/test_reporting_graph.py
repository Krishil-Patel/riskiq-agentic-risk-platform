from __future__ import annotations

import uuid
from unittest.mock import patch

from langgraph.types import Command

from risk_intelligence_ai.contexts.reporting.domain.models import KeyMovement, ReportNarrativeDraft
from risk_intelligence_ai.contexts.reporting.graph.state import ReportingState
from risk_intelligence_ai.platform.db.repositories.report_repository import ReportRepository


def test_reporting_graph_runs_to_reporting_review_interrupt(reporting_graph):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = reporting_graph.invoke(
        ReportingState(
            report_id="forecast_run_daily_002:daily",
            thread_id=thread_id,
        ),
        config,
    )
    state = ReportingState.model_validate(result)

    assert state.report_dataset is not None
    assert state.output is not None
    assert state.validation_status == "valid"
    assert state.output.narrative
    assert state.cited_datasets

    snapshot = reporting_graph.get_state(config)
    assert snapshot.next == ("reporting_review",)


def test_reporting_hil_resume_approve_persists(reporting_graph, tmp_db):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    reporting_graph.invoke(
        ReportingState(
            report_id="forecast_run_daily_002:daily",
            thread_id=thread_id,
        ),
        config,
    )

    result = reporting_graph.invoke(
        Command(resume={"decision": "approve", "feedback": "ready to publish", "approver_id": "rep-1"}),
        config,
    )
    state = ReportingState.model_validate(result)

    assert state.review_status == "approved"
    assert state.approver_id == "rep-1"

    draft = ReportRepository(tmp_db["db_path"]).get_narrative_draft("forecast_run_daily_002:daily")
    assert draft is not None
    assert draft["narrative"] == state.output.narrative
    assert draft["review_status"] == "approved"


def test_reporting_graph_missing_report_sets_data_error(reporting_graph):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = reporting_graph.invoke(
        ReportingState(
            report_id="missing_run:daily",
            thread_id=thread_id,
        ),
        config,
    )
    state = ReportingState.model_validate(result)

    assert state.data_error is not None
    assert state.output is None


def test_reporting_graph_llm_failure_uses_fallback_figures_only(reporting_graph, monkeypatch):
    monkeypatch.setenv("MAX_RETRIES", "0")
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    with patch(
        "risk_intelligence_ai.contexts.reporting.graph.nodes.draft_narrative.run_narrator_agent",
        side_effect=RuntimeError("llm unavailable"),
    ):
        result = reporting_graph.invoke(
            ReportingState(
                report_id="forecast_run_daily_002:daily",
                thread_id=thread_id,
            ),
            config,
            interrupt_before=["reporting_review"],
        )

    state = ReportingState.model_validate(result)

    assert state.use_fallback is True
    assert state.output is not None
    assert "figures-only" in state.output.narrative.lower()
