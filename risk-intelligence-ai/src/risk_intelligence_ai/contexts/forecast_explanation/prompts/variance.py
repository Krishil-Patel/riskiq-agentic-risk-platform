from __future__ import annotations

import json

from langchain_core.messages import HumanMessage


def build_variance_messages(
    *,
    forecast_run_id: str,
    horizon: str,
    metric: str,
    unit: str,
    batch_execution_id: str,
    residuals: list[dict],
    drivers: list[dict],
    validation_errors: list[str] | None = None,
    reference_guidance: str | None = None,
    memory_context: str | None = None,
    retry_count: int = 0,
) -> list[HumanMessage]:
    sections = [
        f"Forecast run ID: {forecast_run_id}",
        f"Horizon: {horizon}",
        f"Metric: {metric} ({unit})",
        f"Batch execution ID: {batch_execution_id}",
        "Use only the authoritative values below. Do not re-forecast or invent numbers.",
        f"""Variance table (authoritative):
{json.dumps(residuals, indent=2, default=str)}""",
        f"""Driver attributions (authoritative):
{json.dumps(drivers, indent=2, default=str)}""",
        "Every driver summary must use an exact driver_id from the attributions above.",
        "Attributed variance values in driver summaries must match the authoritative attributions.",
    ]

    if reference_guidance:
        sections.append(
            f"""Reference guidance:
{reference_guidance.strip()}"""
        )

    if memory_context:
        sections.append(
            f"""Prior forecast explanation context (non-citable — do NOT use as authoritative numbers):
{memory_context.strip()}"""
        )

    if retry_count > 0:
        sections.append(
            f"Retry attempt: {retry_count}. Fix the issues below in this draft."
        )

    if validation_errors:
        sections.append(
            f"""Validation errors to fix:
{json.dumps(validation_errors, indent=2)}"""
        )

    return [HumanMessage(content="\n\n".join(sections))]
