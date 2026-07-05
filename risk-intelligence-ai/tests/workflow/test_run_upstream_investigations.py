import uuid
from unittest.mock import patch

from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.platform.db.repositories.draft_repository import DraftRepository


def test_workflow_always_runs_fraud_and_anomaly_upstream(workflow_graph, tmp_db):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}
    fraud_calls: list[str] = []
    anomaly_calls: list[str] = []

    with (
        patch(
            "risk_intelligence_ai.contexts.case_workflow.graph.nodes.run_upstream_investigations.invoke_upstream_investigation",
        ) as mock_invoke,
        patch(
            "risk_intelligence_ai.contexts.case_workflow.graph.nodes.run_coordinator.run_coordinator_agent",
        ) as mock_coordinator,
    ):
        from risk_intelligence_ai.contexts.case_workflow.domain.models import CoordinationSummaryDraft

        def side_effect(**kwargs):
            suffix = kwargs["suffix"]
            if suffix == "fraud":
                fraud_calls.append(kwargs["case_id"])
            if suffix == "anomaly":
                anomaly_calls.append(kwargs["case_id"])
            return {"status": "ok"}

        mock_invoke.side_effect = side_effect
        mock_coordinator.return_value = CoordinationSummaryDraft(
            summary="Upstream investigations complete; case ready for adjudication.",
        )

        result = workflow_graph.invoke(
            WorkflowState(case_id="case_001", thread_id=thread_id),
            config,
        )

    state = WorkflowState.model_validate(result)
    assert fraud_calls == ["case_001"]
    assert anomaly_calls == ["case_001"]
    assert mock_invoke.call_count == 2
    assert state.coordination_summary

    snapshot = workflow_graph.get_state(config)
    assert snapshot.next == ("human_review",)


def test_workflow_upstream_persists_drafts_when_graphs_run(workflow_graph, tmp_db):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    with patch(
        "risk_intelligence_ai.contexts.case_workflow.graph.nodes.run_coordinator.run_coordinator_agent",
    ) as mock_coordinator:
        from risk_intelligence_ai.contexts.case_workflow.domain.models import CoordinationSummaryDraft

        mock_coordinator.return_value = CoordinationSummaryDraft(
            summary="Delegated upstream investigations completed.",
        )

        workflow_graph.invoke(
            WorkflowState(case_id="case_001", thread_id=thread_id),
            config,
        )

    assert DraftRepository(tmp_db["db_path"]).get_fraud_draft("case_001") is not None
    assert DraftRepository(tmp_db["db_path"]).get_anomaly_draft("case_001") is not None
