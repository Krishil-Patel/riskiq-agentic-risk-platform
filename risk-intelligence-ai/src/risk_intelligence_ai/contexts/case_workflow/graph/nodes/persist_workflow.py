from risk_intelligence_ai.contexts.anomaly_investigation import memory as anomaly_memory
from risk_intelligence_ai.contexts.case_workflow import memory as workflow_memory
from risk_intelligence_ai.contexts.case_workflow.graph.nodes._deps import (
    get_audit_logger,
    get_draft_repository,
)
from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.contexts.fraud_investigation import memory as investigation_memory
from risk_intelligence_ai.platform.cognee.audit import RememberJob, schedule_remember_jobs
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def _remember_upstream_on_approval(state: WorkflowState) -> list[RememberJob]:
    jobs: list[RememberJob] = []
    if state.fraud_draft is not None:
        jobs.append(
            RememberJob(
                case_id=state.case_id,
                run_id=state.run_id,
                remember_fn=lambda: investigation_memory.remember_approved_draft(
                    case_id=state.case_id,
                    output=state.fraud_draft,
                ),
                audit_event="fraud_memory_remembered",
                actor_type="analyst",
                warning_prefix="Cognee fraud remember skipped",
            )
        )

    if state.anomaly_draft is not None:
        jobs.append(
            RememberJob(
                case_id=state.case_id,
                run_id=state.run_id,
                remember_fn=lambda: anomaly_memory.remember_approved_draft(
                    case_id=state.case_id,
                    output=state.anomaly_draft,
                ),
                audit_event="anomaly_memory_remembered",
                actor_type="analyst",
                warning_prefix="Cognee anomaly remember skipped",
            )
        )

    return jobs


def persist_workflow(state: WorkflowState) -> WorkflowState:
    if blocking_error(state):
        return state

    if state.review_status != "approved" or state.output is None:
        return state

    try:
        get_draft_repository().save_workflow_draft(
            state.case_id,
            state.output.model_dump(),
            updated_by="workflow-agent",
        )
        get_draft_repository().save_adjudication(
            state.case_id,
            {
                "outcome": state.adjudication_outcome,
                "review_status": state.review_status,
                "feedback": state.human_feedback,
                "run_id": state.run_id,
            },
            updated_by="workflow-agent",
        )
        get_audit_logger().log(
            state.case_id,
            "workflow_persisted",
            actor_type="analyst",
            payload={
                "run_id": state.run_id,
                "review_status": state.review_status,
                "adjudication_outcome": state.adjudication_outcome,
            },
        )
    except Exception as exc:
        return state.model_copy(update={"db_error": f"Failed to persist workflow: {exc}"})

    remember_jobs = [
        RememberJob(
            case_id=state.case_id,
            run_id=state.run_id,
            remember_fn=lambda: workflow_memory.remember_workflow_outcome(state),
            audit_event="workflow_memory_remembered",
            actor_type="analyst",
            warning_prefix="Cognee remember skipped",
        ),
        *_remember_upstream_on_approval(state),
    ]
    schedule_remember_jobs(
        remember_jobs,
        get_audit_logger=get_audit_logger,
        flush_case_id=state.case_id,
    )
    return state
