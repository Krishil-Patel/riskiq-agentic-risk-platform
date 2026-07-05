from __future__ import annotations

import os

from risk_intelligence_ai.contexts.case_workflow.domain.models import WorkflowCase
from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.platform.cognee import lifecycle
from risk_intelligence_ai.platform.cognee import memory as cognee_memory

enabled = cognee_memory.enabled


def _dataset_name() -> str:
    return os.environ.get("COGNEE_WORKFLOW_MEMORY_DATASET", "workflow_coordination")


def _build_recall_query(*, case: WorkflowCase, state: WorkflowState) -> str:
    parts = [
        "Workflow coordination context:",
        f"risk_tier={case.risk_tier}",
        f"fraud_score={case.fraud_score}",
        f"anomaly_score={case.anomaly_score}",
        f"evidence_status={case.evidence_status}",
    ]
    if state.routing_decision is not None:
        parts.append(f"assigned_queue={state.routing_decision.assigned_queue}")
        parts.append(f"effective_tier={state.routing_decision.effective_tier}")
    if state.escalations:
        parts.append(f"escalation_reasons={[item.reason for item in state.escalations]}")
    parts.append(f"exclude same case_id={case.case_id}")
    return ", ".join(parts)


def _build_memory_content(state: WorkflowState) -> dict:
    case = state.case
    body: dict = {
        "case_id": state.case_id,
        "coordination_summary": state.coordination_summary,
        "routing_decision": state.routing_decision.model_dump() if state.routing_decision else None,
        "missing_evidence": [item.model_dump() for item in state.missing_evidence],
        "escalations": [item.model_dump() for item in state.escalations],
        "status_updates": [item.model_dump() for item in state.status_updates],
        "adjudication_outcome": state.adjudication_outcome,
        "human_feedback": state.human_feedback,
        "review_status": state.review_status,
        "fraud_draft_summary": state.fraud_draft.summary if state.fraud_draft else None,
        "anomaly_draft_explanation": state.anomaly_draft.explanation if state.anomaly_draft else None,
        "status": "completed_workflow_reference",
    }
    if case is not None:
        body["risk_tier"] = case.risk_tier
        body["fraud_score"] = case.fraud_score
        body["anomaly_score"] = case.anomaly_score
        body["evidence_status"] = case.evidence_status
    return body


def recall_prior_workflows(
    *,
    case_id: str,
    case: WorkflowCase,
    state: WorkflowState,
    top_k: int | None = None,
) -> str | None:
    return cognee_memory.recall_prior(
        dataset_name=_dataset_name(),
        query=_build_recall_query(case=case, state=state),
        case_id=case_id,
        top_k=top_k,
    )


def remember_workflow_outcome(state: WorkflowState) -> None:
    if not enabled():
        return
    payload = lifecycle.improve_memory_payload(
        dataset_name=_dataset_name(),
        case_id=state.case_id,
        agent_id=7,
        memory_type="episodic",
        source_label="Workflow coordination",
        content=_build_memory_content(state),
        approval_status=str(state.review_status or "approved"),
        lineage={"case_id": state.case_id},
        tags=["workflow", str(state.tier or "")],
        thread_id=state.thread_id,
    )
    lifecycle.remember_memory(payload)
