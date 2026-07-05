from collections import Counter
from datetime import datetime

from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import (
    AnomalyCase,
    AnomalyEvidenceItem,
    BaselineComparison,
    EvidenceItem,
    EvidenceType,
    FrequencyDeviation,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.state import AnomalyState
from risk_intelligence_ai.shared.domain.case_columns import BASELINE_COLUMNS, non_null_columns

def _txn_date(txn_ts: str) -> str:
    return datetime.fromisoformat(txn_ts.replace("Z", "+00:00")).date().isoformat()


def current_daily_payment_count(case: AnomalyCase) -> float | None:
    if not case.customer_history:
        return None
    by_day = Counter(_txn_date(txn.txn_ts) for txn in case.customer_history)
    latest_day = max(by_day.keys())
    return float(by_day[latest_day])


def _classify_frequency_deviation(
    current: float | None,
    baseline: float | None,
    std: float | None,
) -> FrequencyDeviation | None:
    if current is None or baseline is None or baseline <= 0:
        return None

    if std is not None and abs(current - baseline) >= std:
        return "high"

    ratio = current / baseline
    if ratio >= 1.5 or ratio <= 0.5:
        return "high"
    if ratio >= 1.2 or ratio <= 0.8:
        return "medium"
    return "low"


def _amount_vs_baseline_text(case: AnomalyCase) -> str | None:
    if case.anomaly is None or case.baseline_txn_amount_daily_mean is None:
        return None

    observed = case.anomaly.value
    mean = case.baseline_txn_amount_daily_mean
    std = case.baseline_txn_amount_daily_std

    if std is not None and observed > mean + std:
        return f"Observed {observed:.0f} exceeds baseline mean {mean:.0f} by more than one std dev."
    if observed > mean:
        return f"Observed {observed:.0f} is above baseline mean {mean:.0f}."
    if observed < mean:
        return f"Observed {observed:.0f} is below baseline mean {mean:.0f}."
    return f"Observed {observed:.0f} matches baseline mean {mean:.0f}."


def _peer_comparison_text(case: AnomalyCase) -> str | None:
    if case.anomaly is None:
        return None

    observed = case.anomaly.value
    if case.peer_p95_daily is not None and observed > case.peer_p95_daily:
        segment = case.peer_segment or "peer group"
        return (
            f"Observed {observed:.0f} exceeds {segment} p95 daily amount "
            f"({case.peer_p95_daily:.0f})."
        )
    if case.peer_median_daily is not None and observed > case.peer_median_daily:
        segment = case.peer_segment or "peer group"
        return (
            f"Observed {observed:.0f} is above {segment} median daily amount "
            f"({case.peer_median_daily:.0f})."
        )
    return None


def build_baseline_comparison(case: AnomalyCase) -> BaselineComparison:
    current_daily = current_daily_payment_count(case)
    return BaselineComparison(
        customer_prior_avg_daily_payments=case.baseline_txn_count_daily_mean,
        current_daily_payments=current_daily,
        peer_p95_daily_payments=case.peer_p95_daily,
        peer_median_daily_payments=case.peer_median_daily,
        frequency_deviation=_classify_frequency_deviation(
            current_daily,
            case.baseline_txn_count_daily_mean,
            case.baseline_txn_count_daily_std,
        ),
        amount_vs_baseline=_amount_vs_baseline_text(case),
        peer_comparison=_peer_comparison_text(case),
    )


_EVIDENCE_TYPE_BY_KIND: dict[str, EvidenceType] = {
    "anomaly_alert": "anomaly_dimension",
    "baselines": "baseline_comparison",
    "peer_stats": "peer_comparison",
    "customer_history": "history",
}


def evidence_items_from_evidence(evidence: list[EvidenceItem]) -> list[AnomalyEvidenceItem]:
    return [
        AnomalyEvidenceItem(
            evidence_type=_EVIDENCE_TYPE_BY_KIND.get(item.kind, "anomaly_dimension"),
            feature=item.kind,
            observation=f"Evidence available from {item.kind}.",
            citation=item.id,
        )
        for item in evidence
    ]


def build_fallback_explanation(state: AnomalyState) -> str:
    parts = [
        f"STRUCTURED NUMERIC COMPARISON (fallback mode) for case {state.case_id}."
    ]
    if state.case is not None:
        parts.append(f"Anomaly score: {state.case.anomaly_score:.2f}.")
    if state.baseline_comparison is not None:
        comparison = state.baseline_comparison
        if comparison.amount_vs_baseline:
            parts.append(comparison.amount_vs_baseline)
        if comparison.peer_comparison:
            parts.append(comparison.peer_comparison)
        if comparison.frequency_deviation:
            parts.append(f"Frequency deviation: {comparison.frequency_deviation}.")
    parts.append("Advisory only — analyst review required.")
    return " ".join(parts)
