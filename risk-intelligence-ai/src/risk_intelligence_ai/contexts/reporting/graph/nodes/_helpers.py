from __future__ import annotations

from risk_intelligence_ai.contexts.reporting.domain.models import (
    KeyMovement,
    ReportMetric,
    ReportNarrativeDraft,
    ReportNarrativeOutput,
)
from risk_intelligence_ai.contexts.reporting.graph.state import ReportingState


def build_metrics_from_dataset(dataset: dict) -> list[ReportMetric]:
    metric_id = str(dataset.get("metric", "txn_count"))
    metric_name = metric_id
    unit = str(dataset.get("unit", "count"))
    metrics: list[ReportMetric] = []

    for point in dataset.get("forecast_points", []):
        period = str(point.get("period", ""))
        actual_value = point.get("actual_value")
        forecast_value = point.get("forecast_value")
        if period and actual_value is not None:
            metrics.append(
                ReportMetric(
                    metric_id=metric_id,
                    name=metric_name,
                    value=float(actual_value),
                    unit=unit,
                    period=period,
                    prior_value=float(forecast_value) if forecast_value is not None else None,
                )
            )

    aggregates = dataset.get("aggregates", {})
    period = str(dataset.get("period", ""))
    variance_pct = aggregates.get("variance_pct")
    if period and variance_pct is not None:
        metrics.append(
            ReportMetric(
                metric_id=f"{metric_id}_variance_pct",
                name=f"{metric_name} variance %",
                value=float(variance_pct),
                unit="percent",
                period=period,
            )
        )

    return metrics


def build_cited_datasets(dataset: dict) -> list[str]:
    cited = list(dataset.get("source_datasets", []))
    report_id = dataset.get("report_id")
    if isinstance(report_id, str) and report_id and report_id not in cited:
        cited.insert(0, report_id)
    return cited


def build_fallback_output(state: ReportingState) -> ReportNarrativeOutput:
    dataset = state.report_dataset or {}
    metrics = state.metrics or build_metrics_from_dataset(dataset)
    period = state.period or str(dataset.get("period", ""))
    cited_datasets = build_cited_datasets(dataset)

    lines: list[str] = []
    key_movements: list[KeyMovement] = []
    for metric in metrics:
        if metric.prior_value is None:
            continue
        direction = "flat"
        if metric.value > metric.prior_value:
            direction = "up"
        elif metric.value < metric.prior_value:
            direction = "down"
        magnitude = f"{metric.value:.0f} vs prior {metric.prior_value:.0f} {metric.unit}"
        lines.append(f"{metric.period}: {metric.name} {magnitude}.")
        key_movements.append(
            KeyMovement(
                metric_id=metric.metric_id,
                direction=direction,
                magnitude=magnitude,
                period=metric.period,
                narrative=f"Authoritative {metric.name} for {metric.period}.",
            )
        )

    narrative = " ".join(
        [
            f"Figures-only management report for {state.report_id}.",
            *lines,
            "Narrative generation unavailable; values sourced from finalized report dataset.",
        ]
    )

    return ReportNarrativeOutput(
        narrative=narrative,
        key_movements=key_movements,
        cited_datasets=cited_datasets,
        period=period,
        report_id=state.report_id,
    )


def merge_draft_with_citations(
    state: ReportingState,
    *,
    draft: ReportNarrativeDraft,
) -> ReportNarrativeOutput:
    dataset = state.report_dataset or {}
    period = state.period or str(dataset.get("period", ""))
    cited_datasets = state.cited_datasets or build_cited_datasets(dataset)
    return ReportNarrativeOutput(
        narrative=draft.narrative,
        key_movements=draft.key_movements,
        cited_datasets=cited_datasets,
        period=period,
        report_id=state.report_id,
    )
