from risk_intelligence_ai.contexts.fraud_investigation.domain.models import EvidenceItem, FraudCase
from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes._helpers import (
    BASELINE_COLUMNS,
    SHAP_COLUMNS,
    non_null_columns,
)


def get_scores(case: FraudCase) -> EvidenceItem:
    return EvidenceItem(
        id="evidences-scores",
        source="score",
        kind="scores",
        payload={
            "fraud_score": case.fraud_score,
            "anomaly_score": case.anomaly_score,
        },
    )


def get_shap(case: FraudCase) -> EvidenceItem | None:
    top_shap = sorted(
        non_null_columns(case, SHAP_COLUMNS).items(),
        key=lambda x: abs(x[1]),
        reverse=True,
    )[:3]
    if not top_shap:
        return None
    return EvidenceItem(
        id="evidences-shap",
        source="shap",
        kind="top_shap",
        payload=dict(top_shap),
    )


def get_baselines(case: FraudCase) -> EvidenceItem | None:
    baseline_values = non_null_columns(case, BASELINE_COLUMNS)
    if not baseline_values:
        return None
    return EvidenceItem(
        id="evidences-baselines",
        source="baseline",
        kind="baselines",
        payload=baseline_values,
    )


def get_rule_hits(case: FraudCase) -> EvidenceItem | None:
    if not case.rule_hits:
        return None
    return EvidenceItem(
        id="evidences-rules",
        source="rule",
        kind="rule_hits",
        payload=[hit.model_dump() for hit in case.rule_hits],
    )


def get_anomaly(case: FraudCase) -> EvidenceItem | None:
    if case.anomaly is None:
        return None
    return EvidenceItem(
        id="evidences-anomaly",
        source="anomaly",
        kind="anomaly_alert",
        payload=case.anomaly.model_dump(),
    )


def get_customer_history(case: FraudCase) -> EvidenceItem | None:
    if not case.customer_history:
        return None
    highest = max(case.customer_history, key=lambda txn: txn.amount)
    return EvidenceItem(
        id="evidences-history",
        source="history",
        kind="highest_txn",
        payload=highest.model_dump(),
    )
