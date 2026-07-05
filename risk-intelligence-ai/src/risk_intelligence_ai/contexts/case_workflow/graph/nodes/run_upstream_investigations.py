from risk_intelligence_ai.contexts.anomaly_investigation.graph.state import AnomalyState
from risk_intelligence_ai.contexts.case_workflow.agents._deps import (
    get_anomaly_graph_getter,
    get_fraud_graph_getter,
)
from risk_intelligence_ai.contexts.case_workflow.agents.subagents._bridge import (
    invoke_upstream_investigation,
)
from risk_intelligence_ai.contexts.case_workflow.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.contexts.case_workflow.tools.workflow import load_anomaly_draft, load_fraud_draft
from risk_intelligence_ai.contexts.fraud_investigation.graph.state import FraudState
from risk_intelligence_ai.shared.kernel.diagnostics import append_warning, blocking_error
from risk_intelligence_ai.shared.observability.kill_switch import is_kill_switch_active


def _run_upstream_agent(
    state: WorkflowState,
    *,
    suffix: str,
    graph_getter,
    state_cls,
    started_action: str,
    completed_action: str,
) -> tuple[WorkflowState, str | None]:
    get_audit_logger().log(
        state.case_id,
        started_action,
        payload={"run_id": state.run_id, "suffix": suffix},
    )
    try:
        invoke_upstream_investigation(
            case_id=state.case_id,
            parent_thread_id=state.thread_id,
            suffix=suffix,
            graph_getter=graph_getter,
            state_cls=state_cls,
        )
        get_audit_logger().log(
            state.case_id,
            completed_action,
            payload={"run_id": state.run_id, "status": "ok"},
        )
        return state, None
    except Exception as exc:
        get_audit_logger().log(
            state.case_id,
            completed_action,
            payload={"run_id": state.run_id, "status": "error", "error": str(exc)},
        )
        return state, str(exc)


def run_upstream_investigations(state: WorkflowState) -> WorkflowState:
    if blocking_error(state):
        return state

    if is_kill_switch_active():
        return state.model_copy(
            update={
                "use_fallback": True,
                "warnings": append_warning(
                    state.warnings,
                    "Upstream investigations skipped (kill-switch active)",
                ),
            }
        )

    updated = state
    errors: list[str] = []

    updated, fraud_error = _run_upstream_agent(
        updated,
        suffix="fraud",
        graph_getter=get_fraud_graph_getter(),
        state_cls=FraudState,
        started_action="upstream_fraud_started",
        completed_action="upstream_fraud_completed",
    )
    if fraud_error:
        errors.append(f"fraud investigation failed: {fraud_error}")

    updated, anomaly_error = _run_upstream_agent(
        updated,
        suffix="anomaly",
        graph_getter=get_anomaly_graph_getter(),
        state_cls=AnomalyState,
        started_action="upstream_anomaly_started",
        completed_action="upstream_anomaly_completed",
    )
    if anomaly_error:
        errors.append(f"anomaly investigation failed: {anomaly_error}")

    fraud_draft = load_fraud_draft(state.case_id)
    anomaly_draft = load_anomaly_draft(state.case_id)

    warnings = list(updated.warnings)
    for message in errors:
        warnings = append_warning(warnings, message)

    update: dict = {
        "fraud_draft": fraud_draft,
        "anomaly_draft": anomaly_draft,
        "warnings": warnings,
    }
    if errors:
        update["llm_error"] = "; ".join(errors)

    return updated.model_copy(update=update)
