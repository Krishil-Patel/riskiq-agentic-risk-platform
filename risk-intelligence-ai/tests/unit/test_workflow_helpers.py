from risk_intelligence_ai.contexts.case_workflow.domain.models import WorkflowCase
from risk_intelligence_ai.contexts.case_workflow.graph.nodes._helpers import (
    build_sla_snapshot,
    detect_missing_evidence,
    route_case,
)


def _sample_case() -> WorkflowCase:
    return WorkflowCase(
        case_id="case_001",
        entity_id="cust_8821",
        risk_tier="Tier3",
        batch_execution_id="batch_2025-06-18",
        case_status="open",
        sla_due_at="2020-01-01T00:00:00Z",
        sla_tier="Tier3",
        evidence_status="missing",
        fraud_score=0.91,
        anomaly_score=0.78,
    )


def test_build_sla_snapshot_marks_overdue():
    sla = build_sla_snapshot("2020-01-01T00:00:00Z", "Tier3")
    assert sla.overdue is True


def test_detect_missing_evidence_flags_drafts():
    missing = detect_missing_evidence(_sample_case(), None, None)
    types = {item.evidence_type for item in missing}
    assert "fraud_analysis" in types
    assert "anomaly_analysis" in types


def test_route_case_assigns_queue():
    decision = route_case(_sample_case(), None)
    assert decision.assigned_queue == "fraud_critical"
    assert decision.effective_tier == "Tier4"
