from __future__ import annotations

from langchain_core.messages import HumanMessage

from risk_intelligence_ai.contexts.reporting.graph.state import ReportingState


def build_narrative_messages(state: ReportingState) -> list[HumanMessage]:
    dataset = state.report_dataset or {}
    metrics = [metric.model_dump() for metric in state.metrics]
    definitions = state.metric_definitions
    explanation = state.current_forecast_explanation or dataset.get("current_forecast_explanation") or dataset.get("explanation_draft")

    sections = [
        f"Report ID: {state.report_id}",
        f"Reporting period: {state.period or dataset.get('period', '')}",
        f"Report type: {dataset.get('report_type', 'forecasting')}",
        f"Metric: {dataset.get('metric', '')} ({dataset.get('unit', '')})",
        f"Batch execution: {dataset.get('batch_execution_id', '')}",
        "",
        "Authoritative metrics (use only these figures):",
        *[f"- {metric}" for metric in metrics],
        "",
        "Metric definitions:",
        *[f"- {definition}" for definition in definitions],
        "",
        "Forecast points:",
        *[f"- {point}" for point in dataset.get("forecast_points", [])],
        "",
        "Driver attributions:",
        *[f"- {driver}" for driver in dataset.get("drivers", [])],
        "",
        "Aggregates:",
        str(dataset.get("aggregates", {})),
    ]

    if state.reference_guidance:
        sections.extend(
            [
                "",
                "Reference guidance (advisory policy context):",
                state.reference_guidance.strip(),
            ]
        )

    if explanation:
        sections.extend(
            [
                "",
                "Current upstream explanation from Agent 5 (advisory only — do not cite as a dataset):",
                str(explanation),
            ]
        )

    if state.memory_context:
        sections.extend(
            [
                "",
                "Prior reporting narrative context (advisory only — non-citable):",
                state.memory_context.strip(),
            ]
        )

    if state.validation_errors:
        sections.extend(
            [
                "",
                "Fix these validation issues from the prior attempt:",
                *[f"- {error}" for error in state.validation_errors],
            ]
        )

    if state.retry_count > 0:
        sections.append(f"\nThis is retry attempt {state.retry_count}.")

    sections.append(
        "\nDraft management commentary with key_movements. "
        "Every figure must come from the authoritative metrics above. "
        "Do not recompute or invent numbers."
    )

    return [HumanMessage(content="\n".join(sections))]
