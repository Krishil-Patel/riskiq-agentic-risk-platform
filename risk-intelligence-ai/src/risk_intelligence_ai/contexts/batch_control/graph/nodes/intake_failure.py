from __future__ import annotations

from risk_intelligence_ai.contexts.batch_control.domain.models import BatchExecution, DQRuleResult
from risk_intelligence_ai.contexts.batch_control.graph.nodes._audit import BATCH_CONTROL_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.batch_control.graph.nodes._deps import (
    get_audit_logger,
)
from risk_intelligence_ai.contexts.batch_control.graph.state import BatchControlState
from risk_intelligence_ai.contexts.batch_control.tools.registry import get_batch_execution, get_dq_rule_results
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def intake_failure(state: BatchControlState) -> BatchControlState:
    if blocking_error(state):
        return state

    execution_data = get_batch_execution(state.execution_id)
    if execution_data is None:
        return state.model_copy(update={"data_error": f"Batch execution not found: {state.execution_id}"})

    failed_rules = [
        DQRuleResult.model_validate(item)
        for item in get_dq_rule_results(state.execution_id)
        if str(item.get("status", "")).lower() == "failed"
    ]

    get_audit_logger().log(
        BATCH_CONTROL_AUDIT_CASE_ID,
        "batch_control_intake_failure",
        payload={
            "run_id": state.run_id,
            "execution_id": state.execution_id,
            "failed_rule_count": len(failed_rules),
        },
    )
    return state.model_copy(
        update={
            "batch_execution": BatchExecution.model_validate(execution_data),
            "failed_rules": failed_rules,
        }
    )
