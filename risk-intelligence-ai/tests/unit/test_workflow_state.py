from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState


def test_workflow_state_defaults():
    state = WorkflowState(case_id="case_001")
    assert state.case_id == "case_001"
    assert state.missing_evidence == []
    assert state.escalations == []
    assert state.status_updates == []
