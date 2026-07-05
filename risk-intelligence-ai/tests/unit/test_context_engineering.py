from risk_intelligence_ai.contexts.fraud_investigation.domain.models import CaseRuleHit, FraudCase
from risk_intelligence_ai.contexts.fraud_investigation.graph.state import FraudState
from risk_intelligence_ai.contexts.fraud_investigation.prompts.evidence_context import (
    citation_ids,
    order_evidence,
    shape_evidence_for_prompt,
)
from risk_intelligence_ai.contexts.fraud_investigation.prompts.narrative import build_narrative_messages
from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository
from risk_intelligence_ai.contexts.fraud_investigation.agents.narrative import (
    build_fraud_narrative_system_prompt,
    select_narrative_model,
)
from risk_intelligence_ai.platform.llm.invoke import AgentInvocationContext


def test_order_evidence_sorts_by_importance():
    evidence = [
        {"id": "evidences-history", "source": "history", "kind": "highest_txn", "payload": {}},
        {"id": "evidences-scores", "source": "score", "kind": "scores", "payload": {}},
        {"id": "evidences-shap", "source": "shap", "kind": "top_shap", "payload": {}},
    ]
    ordered = order_evidence(evidence)
    assert [item["id"] for item in ordered] == [
        "evidences-scores",
        "evidences-shap",
        "evidences-history",
    ]


def test_shape_evidence_for_prompt_strips_null_payload_fields():
    evidence = [
        {
            "id": "evidences-scores",
            "source": "score",
            "kind": "scores",
            "payload": {"fraud_score": 0.9, "anomaly_score": None},
        }
    ]
    shaped = shape_evidence_for_prompt(evidence)
    assert shaped[0]["payload"] == {"fraud_score": 0.9}


def test_citation_ids_lists_evidence_ids():
    evidence = [{"id": "evidences-scores"}, {"id": "evidences-shap"}]
    assert citation_ids(evidence) == ["evidences-scores", "evidences-shap"]


def test_build_narrative_messages_includes_citation_index_and_example():
    messages = build_narrative_messages(
        case_id="case_001",
        risk_tier="Tier2",
        masked_evidence=[
            {"id": "evidences-scores", "source": "score", "kind": "scores", "payload": {}}
        ],
    )
    content = messages[0].content
    assert "Valid citation ids" in content
    assert "evidences-scores" in content
    assert "Contributing factor example" in content


def test_build_narrative_messages_includes_retry_feedback():
    messages = build_narrative_messages(
        case_id="case_001",
        risk_tier="Tier2",
        masked_evidence=[],
        validation_errors=["Banned phrases present: fraud confirmed"],
        retry_count=1,
    )
    content = messages[0].content
    assert "Retry attempt: 1" in content
    assert "Banned phrases present" in content


def test_policy_repository_returns_fraud_narrative_policy():
    text = PolicyRepository().get_policy_text("fraud_narrative_v1")
    assert "Do not make final fraud determinations" in text
    assert "fraud confirmed" in text


def test_select_narrative_model_upgrades_on_retry():
    import os

    state = FraudState(case_id="case_001", retry_count=1)
    assert select_narrative_model(state) == os.environ["RETRY_MODEL_NAME"]


def test_select_narrative_model_upgrades_on_high_complexity():
    import os

    case = FraudCase(
        case_id="case_001",
        entity_id="ent_1",
        risk_tier="Tier2",
        batch_execution_id="batch_1",
        fraud_score=0.91,
        anomaly_score=0.5,
        rule_hits=[
            CaseRuleHit(rule_id="r1", rule_name="velocity", severity="high"),
            CaseRuleHit(rule_id="r2", rule_name="device", severity="medium"),
        ],
    )
    state = FraudState(case_id="case_001", case=case, retry_count=0)
    assert select_narrative_model(state) == os.environ["RETRY_MODEL_NAME"]


def test_fraud_narrative_system_prompt_includes_retry_and_policy():
    ctx = AgentInvocationContext(
        case_id="case_001",
        run_id="run_abc",
        prompt_version="v1",
        retry_count=2,
        risk_tier="Tier1",
        policy_text="Never approve payments.",
    )

    prompt = build_fraud_narrative_system_prompt(ctx)

    assert "retry attempt 2" in prompt.lower()
    assert "Never approve payments." in prompt
    assert "high-priority case" in prompt
