import uuid
from unittest.mock import patch

from langgraph.types import Command

from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.platform.db.repositories.draft_repository import DraftRepository


def test_workflow_graph_runs_to_adjudication_interrupt(workflow_graph):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = workflow_graph.invoke(
        WorkflowState(case_id="case_001", thread_id=thread_id),
        config,
    )
    state = WorkflowState.model_validate(result)

    assert state.case is not None
    assert state.routing_decision is not None
    assert state.output is not None
    assert state.coordination_summary

    snapshot = workflow_graph.get_state(config)
    assert snapshot.next == ("human_review",)


def test_workflow_coordinator_retry_exhaustion_does_not_loop(workflow_graph, monkeypatch):
    monkeypatch.setenv("MAX_RETRIES", "1")
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    with patch(
        "risk_intelligence_ai.contexts.case_workflow.graph.nodes.run_coordinator.run_coordinator_agent",
        side_effect=RuntimeError("LLM unavailable"),
    ):
        result = workflow_graph.invoke(
            WorkflowState(case_id="case_001", thread_id=thread_id),
            config,
        )

    state = WorkflowState.model_validate(result)
    assert state.retry_count == 2
    assert state.use_fallback is True
    assert state.output is not None

    snapshot = workflow_graph.get_state(config)
    assert snapshot.next == ("human_review",)


def test_workflow_hil_resume_approve_persists(workflow_graph, tmp_db):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    workflow_graph.invoke(
        WorkflowState(case_id="case_001", thread_id=thread_id),
        config,
    )

    with patch(
        "risk_intelligence_ai.contexts.case_workflow.graph.nodes.persist_workflow.workflow_memory.remember_workflow_outcome"
    ) as remember_workflow:
        result = workflow_graph.invoke(
            Command(resume={"decision": "approve", "feedback": "adjudicated"}),
            config,
        )

    remember_workflow.assert_called_once()
    state = WorkflowState.model_validate(result)

    assert state.review_status == "approved"
    assert state.adjudication_outcome == "approve"

    draft = DraftRepository(tmp_db["db_path"]).get_workflow_draft("case_001")
    assert draft is not None
    assert draft["coordination_summary"] == state.output.coordination_summary
