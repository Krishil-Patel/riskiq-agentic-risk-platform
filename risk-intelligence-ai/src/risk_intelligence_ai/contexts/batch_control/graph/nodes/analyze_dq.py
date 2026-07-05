from __future__ import annotations

from risk_intelligence_ai.contexts.batch_control.graph.nodes._audit import BATCH_CONTROL_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.batch_control.graph.nodes._deps import get_audit_logger, get_policy_repository
from risk_intelligence_ai.contexts.batch_control.graph.state import BatchControlState
from risk_intelligence_ai.contexts.batch_control.tools.registry import get_dq_metrics
from risk_intelligence_ai.platform.cognee.config import dataset_registry
from risk_intelligence_ai.platform.cognee.lifecycle import recall_context
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def _root_cause_hint(state: BatchControlState) -> str:
    execution = state.batch_execution
    stage = execution.failed_stage if execution else None
    if stage == "dq_validation":
        return "DQ validation failed before downstream model inputs were published."
    if state.critical_rule_count > 0:
        return "Critical data-quality rule failures indicate pipeline inputs are not trustworthy."
    if execution and execution.hold_reason:
        return execution.hold_reason
    return "Batch execution produced failed DQ controls and should remain on hold pending ops review."


def analyze_dq(state: BatchControlState) -> BatchControlState:
    if blocking_error(state):
        return state

    metrics = get_dq_metrics(state.execution_id)
    affected_counts = dict(metrics.get("affected_counts", {}))
    total_failed_records = int(metrics.get("total_failed_records") or 0)
    critical_rule_count = int(metrics.get("critical_rule_count") or 0)

    get_audit_logger().log(
        BATCH_CONTROL_AUDIT_CASE_ID,
        "batch_control_analyze_dq",
        payload={
            "run_id": state.run_id,
            "execution_id": state.execution_id,
            "total_failed_records": total_failed_records,
            "affected_datasets": list(affected_counts),
        },
    )

    updated = state.model_copy(
        update={
            "affected_counts": affected_counts,
            "total_failed_records": total_failed_records,
            "critical_rule_count": critical_rule_count,
            "reference_guidance": (
            recall_context(
                dataset_name=dataset_registry()["ops_runbooks"],
                query=f"Batch runbook guidance for execution_id={state.execution_id}, failed_stage={state.batch_execution.failed_stage if state.batch_execution else ''}, critical_rule_count={critical_rule_count}",
                case_id=state.execution_id,
                thread_id=state.thread_id,
            )
                or get_policy_repository().get_policy_text("batch_control_v1")
            ),
        }
    )
    return updated.model_copy(update={"probable_root_cause_hint": _root_cause_hint(updated)})
