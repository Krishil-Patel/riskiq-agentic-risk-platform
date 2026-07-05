from __future__ import annotations

import uuid
from unittest.mock import patch

from langgraph.types import Command

from risk_intelligence_ai.contexts.batch_control.graph.state import BatchControlState
from risk_intelligence_ai.platform.db.repositories.batch_control_repository import BatchControlRepository


def test_batch_control_graph_runs_to_ops_review_interrupt(batch_control_graph):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = batch_control_graph.invoke(
        BatchControlState(
            execution_id="batch_2025-06-18",
            thread_id=thread_id,
        ),
        config,
    )
    state = BatchControlState.model_validate(result)

    assert state.batch_execution is not None
    assert state.output is not None
    assert state.validation_status == "valid"
    assert state.total_failed_records == 1580
    assert state.output.summary

    snapshot = batch_control_graph.get_state(config)
    assert snapshot.next == ("ops_review",)


def test_batch_control_hil_resume_approve_persists(batch_control_graph, tmp_db):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    batch_control_graph.invoke(
        BatchControlState(
            execution_id="batch_2025-06-18",
            thread_id=thread_id,
        ),
        config,
    )

    result = batch_control_graph.invoke(
        Command(resume={"decision": "approve", "feedback": "Hold stays until rerun", "approver_id": "ops-1"}),
        config,
    )
    state = BatchControlState.model_validate(result)

    assert state.review_status == "approved"
    assert state.approver_id == "ops-1"

    draft = BatchControlRepository(tmp_db["db_path"]).get_incident_draft("batch_2025-06-18")
    assert draft is not None
    assert draft["summary"] == state.output.summary
    assert draft["review_status"] == "approved"


def test_batch_control_missing_execution_sets_data_error(batch_control_graph):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = batch_control_graph.invoke(
        BatchControlState(
            execution_id="missing_batch",
            thread_id=thread_id,
        ),
        config,
    )
    state = BatchControlState.model_validate(result)

    assert state.data_error is not None
    assert state.output is None


def test_batch_control_llm_failure_uses_fallback(batch_control_graph, monkeypatch):
    monkeypatch.setenv("MAX_RETRIES", "0")
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    with patch(
        "risk_intelligence_ai.contexts.batch_control.graph.nodes.draft_incident.run_narrator_agent",
        side_effect=RuntimeError("llm unavailable"),
    ):
        result = batch_control_graph.invoke(
            BatchControlState(
                execution_id="batch_2025-06-18",
                thread_id=thread_id,
            ),
            config,
            interrupt_before=["ops_review"],
        )

    state = BatchControlState.model_validate(result)

    assert state.use_fallback is True
    assert state.output is not None
    assert "figures-only" in state.output.summary.lower()
