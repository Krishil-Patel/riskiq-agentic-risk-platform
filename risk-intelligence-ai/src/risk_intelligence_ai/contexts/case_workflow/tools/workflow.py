from __future__ import annotations

import json
import uuid

from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import AnomalyAnalysisOutput
from risk_intelligence_ai.contexts.case_workflow.domain.models import StatusUpdate, WorkflowCase
from risk_intelligence_ai.contexts.case_workflow.graph.nodes._deps import (
    get_audit_logger,
    get_case_repository,
    get_draft_repository,
)
from risk_intelligence_ai.contexts.fraud_investigation.domain.models import FraudAnalysisOutput
from risk_intelligence_ai.shared.security.tool_allowlist import is_workflow_tool_allowed

ALLOWED_STATUS_FIELDS = frozenset({"case_status", "assigned_queue", "evidence_status"})


def get_case(case_id: str) -> dict:
    """Load workflow case row plus optional fraud and anomaly drafts."""
    if not is_workflow_tool_allowed("get_case"):
        raise PermissionError("get_case is not allowlisted")
    case = WorkflowCase.model_validate(get_case_repository().get_workflow_case(case_id))
    fraud_raw = get_draft_repository().get_fraud_draft(case_id)
    anomaly_raw = get_draft_repository().get_anomaly_draft(case_id)
    return {
        "case": case.model_dump(),
        "fraud_draft": fraud_raw,
        "anomaly_draft": anomaly_raw,
    }


def request_evidence(case_id: str, evidence_type: str) -> StatusUpdate:
    """Log an evidence request for analyst follow-up."""
    if not is_workflow_tool_allowed("request_evidence"):
        raise PermissionError("request_evidence is not allowlisted")
    activity_id = uuid.uuid4().hex
    get_audit_logger().log(
        case_id,
        "evidence_requested",
        actor_type="workflow-agent",
        payload={"activity_id": activity_id, "evidence_type": evidence_type},
    )
    return StatusUpdate(
        field="evidence_request",
        old_value=None,
        new_value=evidence_type,
        updated_by="workflow-agent",
    )


def update_case_status(
    case_id: str,
    fields_json: str,
    *,
    updated_by: str = "workflow-agent",
) -> StatusUpdate:
    """Apply scoped workflow field updates on fraud_case."""
    if not is_workflow_tool_allowed("update_case_status"):
        raise PermissionError("update_case_status is not allowlisted")
    fields = json.loads(fields_json)
    if not isinstance(fields, dict):
        raise ValueError("fields_json must decode to an object")
    disallowed = set(fields) - ALLOWED_STATUS_FIELDS
    if disallowed:
        raise ValueError(f"Disallowed fields: {sorted(disallowed)}")

    repo = get_case_repository()
    before = repo.get_workflow_case(case_id)
    repo.update_workflow_fields(case_id, {k: str(v) for k, v in fields.items()}, updated_by=updated_by)
    field_name = next(iter(fields))
    return StatusUpdate(
        field=field_name,
        old_value=str(before.get(field_name)) if before.get(field_name) is not None else None,
        new_value=str(fields[field_name]),
        updated_by=updated_by,
    )


def load_workflow_case(case_id: str) -> WorkflowCase:
    return WorkflowCase.model_validate(get_case_repository().get_workflow_case(case_id))


def load_fraud_draft(case_id: str) -> FraudAnalysisOutput | None:
    raw = get_draft_repository().get_fraud_draft(case_id)
    if raw is None:
        return None
    return FraudAnalysisOutput.model_validate(raw)


def load_anomaly_draft(case_id: str) -> AnomalyAnalysisOutput | None:
    raw = get_draft_repository().get_anomaly_draft(case_id)
    if raw is None:
        return None
    return AnomalyAnalysisOutput.model_validate(raw)
