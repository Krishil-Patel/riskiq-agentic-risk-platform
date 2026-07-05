import uuid
from unittest.mock import patch

from risk_intelligence_ai.contexts.case_workflow.domain.models import CoordinationSummaryDraft
from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.platform.db.repositories.draft_repository import DraftRepository


def test_workflow_refresh_upstream_after_upstream_node_persists_fraud_draft(
    workflow_graph, tmp_db
):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    with patch(
        "risk_intelligence_ai.contexts.case_workflow.graph.nodes.run_coordinator.run_coordinator_agent",
        return_value=CoordinationSummaryDraft(
            summary="Upstream investigations completed and summarized.",
        ),
    ):
        result = workflow_graph.invoke(
            WorkflowState(case_id="case_001", thread_id=thread_id),
            config,
        )

    state = WorkflowState.model_validate(result)
    assert state.fraud_draft is not None
    assert DraftRepository(tmp_db["db_path"]).get_fraud_draft("case_001") is not None

    snapshot = workflow_graph.get_state(config)
    assert snapshot.next == ("human_review",)
