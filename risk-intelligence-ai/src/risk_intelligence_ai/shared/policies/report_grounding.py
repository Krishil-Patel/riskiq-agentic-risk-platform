from __future__ import annotations

import re

from risk_intelligence_ai.contexts.reporting.domain.models import ReportMetric, ReportNarrativeOutput

REPORT_BANNED_PHRASES = [
    "we forecast",
    "projected to",
    "will reach",
    "expected to hit",
    "re-forecast",
    "reforecast",
]


def check_report_banned_phrases(*texts: str) -> list[str]:
    combined = " ".join(t or "" for t in texts).lower()
    return [phrase for phrase in REPORT_BANNED_PHRASES if phrase in combined]


def _strip_iso_dates(text: str) -> str:
    return re.sub(r"\d{4}-\d{2}-\d{2}", "[period]", text)


def _authoritative_numbers(metrics: list[ReportMetric]) -> set[str]:
    numbers: set[str] = set()
    for metric in metrics:
        numbers.add(f"{metric.value:.0f}")
        numbers.add(f"{metric.value:.2f}")
        if metric.prior_value is not None:
            numbers.add(f"{metric.prior_value:.0f}")
            numbers.add(f"{metric.prior_value:.2f}")
    return {value for value in numbers if value}


def validate_report_output(
    output: ReportNarrativeOutput,
    *,
    metrics: list[ReportMetric],
    report_dataset: dict,
) -> list[str]:
    errors: list[str] = []

    banned = check_report_banned_phrases(output.narrative)
    if banned:
        errors.append(f"Banned report phrases present: {banned}")

    if not output.narrative:
        errors.append("Missing narrative")
    if not output.period:
        errors.append("Missing period")
    if not output.cited_datasets:
        errors.append("Missing cited_datasets")

    expected_sources = set(report_dataset.get("source_datasets", []))
    missing_sources = [source for source in expected_sources if source not in output.cited_datasets]
    if missing_sources:
        errors.append(f"Missing required dataset citations: {missing_sources}")

    authoritative = _authoritative_numbers(metrics)
    if authoritative:
        scrubbed_narrative = _strip_iso_dates(output.narrative)
        found_numbers = set(re.findall(r"\d[\d,]*\.?\d*", scrubbed_narrative))
        normalized_found = {value.replace(",", "").rstrip(".") for value in found_numbers}
        unknown = [value for value in normalized_found if value not in authoritative and value not in {"0", "0.0"}]
        if unknown:
            errors.append(f"Narrative contains uncited figures: {unknown[:5]}")

    if not output.key_movements:
        errors.append("Missing key_movements")

    return errors
