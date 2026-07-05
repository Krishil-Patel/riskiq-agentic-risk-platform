from risk_intelligence_ai.contexts.case_workflow.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.case_workflow.graph.nodes._helpers import (
    derive_evidence_status,
    detect_missing_evidence,
    route_case,
)
from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.contexts.case_workflow.tools.workflow import (
    load_anomaly_draft,
    load_fraud_draft,
    update_case_status,
)
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def refresh_upstream(state: WorkflowState) -> WorkflowState:
    if blocking_error(state) or state.case is None:
        return state

    fraud_draft = load_fraud_draft(state.case_id)
    anomaly_draft = load_anomaly_draft(state.case_id)
    missing = detect_missing_evidence(state.case, fraud_draft, anomaly_draft)
    evidence_status = derive_evidence_status(state.case, missing)
    routing = route_case(state.case, fraud_draft)

    status_updates = list(state.status_updates)
    previous_queue = state.routing_decision.assigned_queue if state.routing_decision else None
    if previous_queue and routing.assigned_queue != previous_queue:
        try:
            status_updates.append(
                update_case_status(
                    state.case_id,
                    '{"assigned_queue": "' + routing.assigned_queue + '"}',
                )
            )
            get_audit_logger().log(
                state.case_id,
                "refresh_upstream",
                payload={
                    "run_id": state.run_id,
                    "previous_queue": previous_queue,
                    "assigned_queue": routing.assigned_queue,
                },
            )
        except Exception as exc:
            return state.model_copy(update={"db_error": f"Queue refresh failed: {exc}"})

    updated_missing = []
    for item in missing:
        prior = next((m for m in state.missing_evidence if m.evidence_type == item.evidence_type), None)
        updated_missing.append(
            item.model_copy(update={"requested": prior.requested if prior else item.requested})
        )

    return state.model_copy(
        update={
            "fraud_draft": fraud_draft,
            "anomaly_draft": anomaly_draft,
            "missing_evidence": updated_missing,
            "evidence_status": evidence_status,
            "routing_decision": routing,
            "tier": routing.effective_tier,
            "status_updates": status_updates,
        }
    )
