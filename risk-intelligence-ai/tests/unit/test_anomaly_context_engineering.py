from risk_intelligence_ai.contexts.anomaly_investigation.agents.explainer import (
    build_anomaly_explanation_system_prompt,
    select_explainer_model,
)
from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import AnomalyCase
from risk_intelligence_ai.contexts.anomaly_investigation.graph.state import AnomalyState
from risk_intelligence_ai.contexts.anomaly_investigation.prompts.evidence_context import (
    citation_ids,
    order_evidence,
    shape_evidence_for_prompt,
)
from risk_intelligence_ai.contexts.anomaly_investigation.prompts.explanation import (
    build_explanation_messages,
)
from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository
from risk_intelligence_ai.platform.llm.invoke import AgentInvocationContext


def test_order_evidence_sorts_by_importance():
    evidence = [
        {"id": "evidences-history", "source": "history", "kind": "customer_history", "payload": {}},
        {"id": "evidences-anomaly", "source": "anomaly", "kind": "anomaly_alert", "payload": {}},
        {"id": "evidences-peer", "source": "peer", "kind": "peer_stats", "payload": {}},
    ]
    ordered = order_evidence(evidence)
    assert [item["id"] for item in ordered] == [
        "evidences-anomaly",
        "evidences-peer",
        "evidences-history",
    ]


def test_build_explanation_messages_includes_baseline_comparison():
    messages = build_explanation_messages(
        case_id="case_001",
        anomaly_score=0.78,
        baseline_comparison={"frequency_deviation": "high"},
        masked_evidence=[
            {"id": "evidences-anomaly", "source": "anomaly", "kind": "anomaly_alert", "payload": {}}
        ],
    )
    content = messages[0].content
    assert "Baseline comparison" in content
    assert "frequency_deviation" in content
    assert "evidences-anomaly" in content
    assert "Evidence item example" in content


def test_build_explanation_messages_includes_retry_feedback():
    messages = build_explanation_messages(
        case_id="case_001",
        anomaly_score=0.78,
        baseline_comparison=None,
        masked_evidence=[],
        validation_errors=["Missing evidence citations: missing-id"],
        retry_count=1,
    )
    content = messages[0].content
    assert "Retry attempt: 1" in content
    assert "Missing evidence citations" in content


def test_policy_repository_returns_anomaly_explanation_policy():
    text = PolicyRepository().get_policy_text("anomaly_explanation_v1")
    assert "Present hypotheses, not conclusions" in text
    assert "fraud confirmed" in text


def test_select_explainer_model_upgrades_on_retry():
    import os

    state = AnomalyState(case_id="case_001", retry_count=1)
    assert select_explainer_model(state) == os.environ["RETRY_MODEL_NAME"]


def test_select_explainer_model_upgrades_on_high_anomaly_score():
    import os

    case = AnomalyCase(
        case_id="case_001",
        entity_id="ent_1",
        batch_execution_id="batch_1",
        anomaly_score=0.91,
    )
    state = AnomalyState(case_id="case_001", case=case, retry_count=0)
    assert select_explainer_model(state) == os.environ["RETRY_MODEL_NAME"]


def test_anomaly_explanation_system_prompt_includes_retry_and_policy():
    ctx = AgentInvocationContext(
        case_id="case_001",
        run_id="run_abc",
        prompt_version="v1",
        retry_count=2,
        risk_tier="0.9100",
        policy_text="Include data-quality alternatives.",
    )

    prompt = build_anomaly_explanation_system_prompt(ctx)

    assert "retry attempt 2" in prompt.lower()
    assert "Include data-quality alternatives." in prompt
    assert "high anomaly score" in prompt


def test_citation_ids_lists_evidence_ids():
    evidence = [{"id": "evidences-anomaly"}, {"id": "evidences-peer"}]
    assert citation_ids(evidence) == ["evidences-anomaly", "evidences-peer"]


def test_shape_evidence_for_prompt_strips_null_payload_fields():
    evidence = [
        {
            "id": "evidences-anomaly",
            "source": "anomaly",
            "kind": "anomaly_alert",
            "payload": {"anomaly_score": 0.78, "alert_id": None},
        }
    ]
    shaped = shape_evidence_for_prompt(evidence)
    assert shaped[0]["payload"] == {"anomaly_score": 0.78}
