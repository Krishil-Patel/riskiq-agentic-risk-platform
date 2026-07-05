from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage

from risk_intelligence_ai.contexts.batch_control.graph.state import BatchControlState


def build_narrative_messages(state: BatchControlState) -> list:
    execution = state.batch_execution
    lines = [
        f"Execution ID: {state.execution_id}",
        f"Pipeline: {execution.pipeline_name if execution else ''}",
        f"Status: {execution.status if execution else ''}",
        f"Failed stage: {execution.failed_stage if execution else ''}",
        f"Hold reason: {execution.hold_reason if execution else ''}",
        f"Total failed records: {state.total_failed_records}",
        f"Critical failed rules: {state.critical_rule_count}",
        f"Root cause hint: {state.probable_root_cause_hint or ''}",
        "Failed rules:",
    ]
    for rule in state.failed_rules:
        lines.append(
            f"- {rule.rule_id} | {rule.rule_name} | dataset={rule.dataset_name} | "
            f"severity={rule.severity} | failed_records={rule.failed_records} | message={rule.message or ''}"
        )
    lines.append("Affected datasets:")
    for dataset_name, count in state.affected_counts.items():
        lines.append(f"- {dataset_name}: {count} records")
    if state.reference_guidance:
        lines.extend(
            [
                "Reference guidance:",
                state.reference_guidance.strip(),
            ]
        )

    return [
        SystemMessage(
            content="""You are an operations incident drafting assistant.
Use only the provided batch execution and DQ findings.
Do not invent metrics, remediation outcomes, or release decisions."""
        ),
        HumanMessage(content="\n".join(lines)),
    ]
