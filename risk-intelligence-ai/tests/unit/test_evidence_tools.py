from unittest.mock import MagicMock, patch

from risk_intelligence_ai.contexts.fraud_investigation.domain.models import (
    CaseAnomaly,
    CaseRuleHit,
    CaseTransaction,
    FraudCase,
)
from risk_intelligence_ai.contexts.fraud_investigation.tools.evidence import (
    get_anomaly,
    get_baselines,
    get_customer_history,
    get_rule_hits,
    get_scores,
    get_shap,
)
from risk_intelligence_ai.contexts.fraud_investigation.tools.registry import run_evidence_tools


def _sample_case() -> FraudCase:
    return FraudCase(
        case_id="case_001",
        entity_id="cust_8821",
        risk_tier="Tier3",
        batch_execution_id="batch_2025-06-18",
        fraud_score=0.91,
        anomaly_score=0.78,
        shap_velocity_24h=0.34,
        shap_new_device=0.28,
        shap_amount_zscore=0.19,
        baseline_txn_amount_daily_mean=420.0,
        baseline_txn_amount_daily_std=95.0,
        rule_hits=[
            CaseRuleHit(
                rule_id="R-0142",
                rule_name="velocity_24h",
                severity="high",
                description="More than 5 transactions in 24 hours",
            ),
        ],
        customer_history=[
            CaseTransaction(
                txn_id="txn_100",
                amount=120.0,
                channel="mobile",
                device_id="dev_known_01",
                txn_ts="2025-06-17T10:00:00Z",
            ),
            CaseTransaction(
                txn_id="txn_102",
                amount=9840.0,
                channel="web",
                device_id="dev_new_99",
                txn_ts="2025-06-18T09:15:00Z",
            ),
        ],
        anomaly=CaseAnomaly(
            alert_id="anom_441",
            feature="txn_amount_daily",
            value=9840.0,
            expected_range=(200.0, 800.0),
        ),
    )


def test_get_scores_returns_fixed_evidence_id():
    item = get_scores(_sample_case())
    assert item.id == "evidences-scores"
    assert item.payload == {"fraud_score": 0.91, "anomaly_score": 0.78}


def test_get_shap_returns_top_features():
    item = get_shap(_sample_case())
    assert item is not None
    assert item.id == "evidences-shap"
    assert len(item.payload) == 3


def test_get_shap_returns_none_when_empty():
    case = _sample_case().model_copy(
        update={
            "shap_velocity_24h": None,
            "shap_new_device": None,
            "shap_amount_zscore": None,
            "shap_geo_distance_km": None,
            "shap_merchant_category_mismatch": None,
        }
    )
    assert get_shap(case) is None


def test_get_customer_history_returns_highest_txn():
    item = get_customer_history(_sample_case())
    assert item is not None
    assert item.payload["txn_id"] == "txn_102"
    assert item.payload["amount"] == 9840.0


def test_run_evidence_tools_runs_all_allowed_tools():
    evidence = run_evidence_tools(_sample_case())
    ids = {item.id for item in evidence}
    assert ids == {
        "evidences-scores",
        "evidences-shap",
        "evidences-baselines",
        "evidences-rules",
        "evidences-anomaly",
        "evidences-history",
    }


def test_run_evidence_tools_respects_allowlist():
    case = _sample_case()
    with patch(
        "risk_intelligence_ai.contexts.fraud_investigation.tools.registry.is_tool_allowed",
        side_effect=lambda name: name in {"get_scores", "get_rule_hits"},
    ):
        evidence = run_evidence_tools(case)
    assert {item.id for item in evidence} == {"evidences-scores", "evidences-rules"}


def test_run_evidence_tools_logs_each_invocation():
    case = _sample_case()
    audit_logger = MagicMock()
    run_evidence_tools(case, audit_logger=audit_logger)
    assert audit_logger.log.call_count == 6
    logged_tools = {call.kwargs["payload"]["tool"] for call in audit_logger.log.call_args_list}
    assert logged_tools == {
        "get_scores",
        "get_shap",
        "get_baselines",
        "get_rule_hits",
        "get_anomaly",
        "get_customer_history",
    }


def test_get_baselines_and_anomaly_and_rule_hits():
    case = _sample_case()
    baselines = get_baselines(case)
    assert baselines is not None
    assert baselines.id == "evidences-baselines"

    rules = get_rule_hits(case)
    assert rules is not None
    assert len(rules.payload) == 1

    anomaly = get_anomaly(case)
    assert anomaly is not None
    assert anomaly.payload["alert_id"] == "anom_441"
