import uuid

from risk_intelligence_ai.contexts.fraud_investigation.graph.state import FraudState
from risk_intelligence_ai.platform.db.repositories.draft_repository import DraftRepository


def test_fraud_graph_completes_and_persists_draft(fraud_graph, tmp_db):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = fraud_graph.invoke(
        FraudState(case_id="case_001", thread_id=thread_id),
        config,
    )
    state = FraudState.model_validate(result)

    assert state.case is not None
    assert state.evidence
    assert state.output is not None
    assert state.summary
    assert state.review_status == "pending_analyst_review"
    assert state.output.review_status == "pending_analyst_review"

    snapshot = fraud_graph.get_state(config)
    assert snapshot.next == ()

    draft = DraftRepository(tmp_db["db_path"]).get_fraud_draft("case_001")
    assert draft is not None
    assert draft["summary"] == state.output.summary


def test_fraud_graph_loads_case_002(fraud_graph):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = fraud_graph.invoke(
        FraudState(case_id="case_002", thread_id=thread_id),
        config,
    )
    state = FraudState.model_validate(result)
    assert state.case.case_id == "case_002"
