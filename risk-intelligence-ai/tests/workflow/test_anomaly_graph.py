import uuid

from risk_intelligence_ai.contexts.anomaly_investigation.graph.state import AnomalyState
from risk_intelligence_ai.platform.db.repositories.draft_repository import DraftRepository


def test_anomaly_graph_loads_case_001(anomaly_graph, tmp_db):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = anomaly_graph.invoke(
        AnomalyState(case_id="case_001", thread_id=thread_id),
        config,
    )
    state = AnomalyState.model_validate(result)

    assert state.case is not None
    assert state.case.case_id == "case_001"
    assert state.case.anomaly_score == 0.78
    assert state.case.peer_segment == "retail_mobile"
    assert state.case.anomaly is not None
    assert state.case.anomaly.alert_id == "anom_441"
    assert len(state.case.customer_history) == 3
    assert state.evidence
    assert {item.id for item in state.evidence} == {
        "evidences-anomaly",
        "evidences-baselines",
        "evidences-peer",
        "evidences-history",
    }
    assert state.baseline_comparison is not None
    assert state.baseline_comparison.peer_p95_daily_payments == 720.0
    assert state.baseline_comparison.amount_vs_baseline is not None
    assert state.explanation is not None
    assert state.likely_cause_class == "mixed_signals"
    assert state.confidence_qualitative == "medium"
    assert len(state.evidence_items) == 1
    assert state.evidence_items[0].citation == "evidences-baselines"
    assert state.output is not None
    assert state.validation_status == "valid"
    assert state.output.explanation == state.explanation
    assert state.output.non_authoritative is True
    assert state.review_status == "pending_analyst_review"

    snapshot = anomaly_graph.get_state(config)
    assert snapshot.next == ()

    draft = DraftRepository(tmp_db["db_path"]).get_anomaly_draft("case_001")
    assert draft is not None
    assert draft["explanation"] == state.output.explanation


def test_anomaly_graph_loads_case_002(anomaly_graph):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = anomaly_graph.invoke(
        AnomalyState(case_id="case_002", thread_id=thread_id),
        config,
    )
    state = AnomalyState.model_validate(result)

    assert state.case is not None
    assert state.case.case_id == "case_002"


def test_anomaly_graph_missing_case_sets_data_error(anomaly_graph):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = anomaly_graph.invoke(
        AnomalyState(case_id="case_missing", thread_id=thread_id),
        config,
    )
    state = AnomalyState.model_validate(result)

    assert state.case is None
    assert state.data_error is not None
    assert "not found" in state.data_error.lower()
