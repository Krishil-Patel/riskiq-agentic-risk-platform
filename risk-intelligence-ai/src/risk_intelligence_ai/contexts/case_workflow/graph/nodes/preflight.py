from pydantic import ValidationError

from risk_intelligence_ai.contexts.case_workflow import memory as workflow_memory
from risk_intelligence_ai.contexts.case_workflow.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.case_workflow.graph.nodes._helpers import (
    build_sla_snapshot,
    check_escalations,
    derive_evidence_status,
    detect_missing_evidence,
    route_case,
)
from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.contexts.case_workflow.tools.workflow import (
    load_anomaly_draft,
    load_fraud_draft,
    load_workflow_case,
    request_evidence,
    update_case_status,
)
from risk_intelligence_ai.platform.cognee.config import dataset_registry
from risk_intelligence_ai.platform.cognee.lifecycle import recall_context
from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository
from risk_intelligence_ai.shared.kernel.diagnostics import append_warning, blocking_error


def preflight(state: WorkflowState) -> WorkflowState:
    if blocking_error(state):
        return state

    try:
        case = load_workflow_case(state.case_id)
        fraud_draft = load_fraud_draft(state.case_id)
        anomaly_draft = load_anomaly_draft(state.case_id)
    except ValidationError as exc:
        return state.model_copy(update={"data_error": f"Case validation failed: {exc}"})
    except ValueError as exc:
        return state.model_copy(update={"data_error": str(exc)})
    except Exception as exc:
        return state.model_copy(update={"fatal_error": f"Preflight failed: {exc}"})

    sla = build_sla_snapshot(case.sla_due_at, case.sla_tier)
    missing = detect_missing_evidence(case, fraud_draft, anomaly_draft)
    evidence_status = derive_evidence_status(case, missing)
    routing = route_case(case, fraud_draft)
    escalations = check_escalations(case, sla)

    status_updates = []
    updated_missing: list = []
    try:
        status_updates.append(
            update_case_status(
                state.case_id,
                '{"case_status": "in_progress", "assigned_queue": "' + routing.assigned_queue + '"}',
            )
        )
        for item in missing:
            if not item.requested:
                status_updates.append(request_evidence(state.case_id, item.evidence_type))
                updated_missing.append(item.model_copy(update={"requested": True}))
            else:
                updated_missing.append(item)
    except Exception as exc:
        return state.model_copy(update={"db_error": f"Workflow tracking failed: {exc}"})

    if escalations:
        try:
            status_updates.append(
                update_case_status(state.case_id, '{"case_status": "escalated"}')
            )
        except Exception as exc:
            return state.model_copy(update={"db_error": f"Escalation update failed: {exc}"})

    get_audit_logger().log(
        state.case_id,
        "preflight",
        payload={
            "run_id": state.run_id,
            "tier": routing.effective_tier,
            "queue": routing.assigned_queue,
            "missing_evidence_count": len(missing),
            "escalation_count": len(escalations),
        },
    )

    updated = state.model_copy(
        update={
            "case": case,
            "tier": routing.effective_tier,
            "evidence_status": evidence_status,
            "sla": sla,
            "fraud_draft": fraud_draft,
            "anomaly_draft": anomaly_draft,
            "missing_evidence": updated_missing,
            "routing_decision": routing,
            "escalations": escalations,
            "status_updates": status_updates,
            "reference_guidance": (
                recall_context(
                    dataset_name=dataset_registry()["workflow_guidance"],
                    query=f"Workflow guidance for case_id={state.case_id}, queue={routing.assigned_queue}, risk_tier={routing.effective_tier}, escalation_reasons={[item.reason for item in escalations]}",
                    case_id=state.case_id,
                    thread_id=state.thread_id,
                )
                or PolicyRepository().get_policy_text("workflow_coordinator_v1")
            ),
        }
    )

    if not workflow_memory.enabled():
        return updated

    partial_state = updated.model_copy(
        update={
            "routing_decision": routing,
            "escalations": escalations,
        }
    )
    try:
        memory_context = workflow_memory.recall_prior_workflows(
            case_id=state.case_id,
            case=case,
            state=partial_state,
        )
    except Exception as exc:
        get_audit_logger().log(
            state.case_id,
            "workflow_memory_recalled",
            payload={
                "run_id": state.run_id,
                "status": "error",
                "error": str(exc),
            },
        )
        return updated.model_copy(
            update={
                "warnings": append_warning(
                    updated.warnings,
                    f"Cognee recall skipped: {exc}",
                ),
            }
        )

    get_audit_logger().log(
        state.case_id,
        "workflow_memory_recalled",
        payload={
            "run_id": state.run_id,
            "status": "ok",
            "result_count": 1 if memory_context else 0,
        },
    )
    return updated.model_copy(update={"memory_context": memory_context})
