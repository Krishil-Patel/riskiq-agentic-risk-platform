from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import (
    AnomalyCase,
    EvidenceItem,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes._helpers import (
    BASELINE_COLUMNS,
    current_daily_payment_count,
    non_null_columns,
)


def get_anomaly(case: AnomalyCase) -> EvidenceItem | None:
    if case.anomaly is None:
        return None
    return EvidenceItem(
        id="evidences-anomaly",
        source="anomaly",
        kind="anomaly_alert",
        payload={
            "anomaly_score": case.anomaly_score,
            **case.anomaly.model_dump(),
        },
    )


def get_baselines(case: AnomalyCase) -> EvidenceItem | None:
    baseline_values = non_null_columns(case, BASELINE_COLUMNS)
    if not baseline_values:
        return None
    return EvidenceItem(
        id="evidences-baselines",
        source="baseline",
        kind="baselines",
        payload=baseline_values,
    )


def get_peer_stats(case: AnomalyCase) -> EvidenceItem | None:
    if (
        case.peer_segment is None
        and case.peer_median_daily is None
        and case.peer_p95_daily is None
    ):
        return None
    return EvidenceItem(
        id="evidences-peer",
        source="peer",
        kind="peer_stats",
        payload={
            "peer_segment": case.peer_segment,
            "peer_median_daily": case.peer_median_daily,
            "peer_p95_daily": case.peer_p95_daily,
        },
    )


def get_history(case: AnomalyCase) -> EvidenceItem | None:
    if not case.customer_history:
        return None
    highest = max(case.customer_history, key=lambda txn: txn.amount)
    current_daily = current_daily_payment_count(case)
    return EvidenceItem(
        id="evidences-history",
        source="history",
        kind="customer_history",
        payload={
            "txn_count": len(case.customer_history),
            "current_daily_payments": current_daily,
            "highest_txn": highest.model_dump(),
        },
    )
