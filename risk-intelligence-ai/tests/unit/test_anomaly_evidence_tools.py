from unittest.mock import MagicMock, patch

from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import (
    AnomalyCase,
)
from risk_intelligence_ai.contexts.fraud_investigation.domain.models import (
    CaseAnomaly,
    CaseTransaction,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes._helpers import (
    build_baseline_comparison,
)
from risk_intelligence_ai.contexts.anomaly_investigation.tools.evidence import (
    get_anomaly,
    get_baselines,
    get_history,
    get_peer_stats,
)
from risk_intelligence_ai.contexts.anomaly_investigation.tools.registry import run_evidence_tools


def _sample_case() -> AnomalyCase:
    return AnomalyCase(
        case_id="case_001",
        entity_id="cust_8821",
        batch_execution_id="batch_2025-06-18",
        anomaly_score=0.78,
        baseline_txn_amount_daily_mean=420.0,
        baseline_txn_amount_daily_std=95.0,
        baseline_txn_count_daily_mean=2.1,
        baseline_txn_count_daily_std=0.8,
        peer_segment="retail_mobile",
        peer_median_daily=380.0,
        peer_p95_daily=720.0,
        customer_history=[
            CaseTransaction(
                txn_id="txn_100",
                amount=120.0,
                channel="mobile",
                device_id="dev_known_01",
                txn_ts="2025-06-17T10:00:00Z",
            ),
            CaseTransaction(
                txn_id="txn_101",
                amount=85.5,
                channel="mobile",
                device_id="dev_known_01",
                txn_ts="2025-06-17T14:30:00Z",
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


def test_get_anomaly_includes_score_and_alert():
    item = get_anomaly(_sample_case())
    assert item is not None
    assert item.id == "evidences-anomaly"
    assert item.payload["anomaly_score"] == 0.78
    assert item.payload["alert_id"] == "anom_441"


def test_get_peer_stats_returns_segment_and_percentiles():
    item = get_peer_stats(_sample_case())
    assert item is not None
    assert item.id == "evidences-peer"
    assert item.payload["peer_segment"] == "retail_mobile"
    assert item.payload["peer_p95_daily"] == 720.0


def test_get_history_includes_daily_count_and_highest_txn():
    item = get_history(_sample_case())
    assert item is not None
    assert item.id == "evidences-history"
    assert item.payload["txn_count"] == 3
    assert item.payload["current_daily_payments"] == 1.0
    assert item.payload["highest_txn"]["txn_id"] == "txn_102"


def test_run_evidence_tools_runs_all_allowed_tools():
    evidence = run_evidence_tools(_sample_case())
    assert {item.id for item in evidence} == {
        "evidences-anomaly",
        "evidences-baselines",
        "evidences-peer",
        "evidences-history",
    }


def test_run_evidence_tools_respects_allowlist():
    case = _sample_case()
    with patch(
        "risk_intelligence_ai.contexts.anomaly_investigation.tools.registry.is_anomaly_tool_allowed",
        side_effect=lambda name: name in {"get_anomaly", "get_peer_stats"},
    ):
        evidence = run_evidence_tools(case)
    assert {item.id for item in evidence} == {"evidences-anomaly", "evidences-peer"}


def test_run_evidence_tools_logs_each_invocation():
    case = _sample_case()
    audit_logger = MagicMock()
    run_evidence_tools(case, audit_logger=audit_logger)
    assert audit_logger.log.call_count == 4
    logged_tools = {call.kwargs["payload"]["tool"] for call in audit_logger.log.call_args_list}
    assert logged_tools == {"get_anomaly", "get_baselines", "get_peer_stats", "get_history"}


def test_build_baseline_comparison_for_case_001():
    comparison = build_baseline_comparison(_sample_case())

    assert comparison.customer_prior_avg_daily_payments == 2.1
    assert comparison.current_daily_payments == 1.0
    assert comparison.peer_p95_daily_payments == 720.0
    assert comparison.frequency_deviation == "high"
    assert comparison.amount_vs_baseline is not None
    assert "9840" in comparison.amount_vs_baseline
    assert comparison.peer_comparison is not None
    assert "p95" in comparison.peer_comparison
