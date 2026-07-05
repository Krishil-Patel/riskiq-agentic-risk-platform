from risk_intelligence_ai.contexts.case_workflow.domain.models import (
    Escalation,
    FraudCaseWorkflowOutput,
    MissingEvidenceItem,
    RoutingDecision,
    WorkflowCase,
)


def test_workflow_case_validates_seed_shape():
    case = WorkflowCase(
        case_id="case_001",
        entity_id="cust_8821",
        risk_tier="Tier3",
        batch_execution_id="batch_2025-06-18",
        case_status="open",
        sla_due_at="2025-06-19T14:00:00Z",
        sla_tier="Tier3",
        evidence_status="missing",
        assigned_queue=None,
        fraud_score=0.91,
        anomaly_score=0.78,
    )
    assert case.case_id == "case_001"


def test_fraud_case_workflow_output_round_trip():
    output = FraudCaseWorkflowOutput(
        routing_decision=RoutingDecision(
            assigned_queue="fraud_high",
            effective_tier="Tier3",
            sla_tier="Tier3",
            rule_id="ROUTE_TIER_QUEUE_V1",
            rationale="test",
        ),
        missing_evidence=[
            MissingEvidenceItem(evidence_type="fraud_analysis", reason="missing draft")
        ],
        escalations=[Escalation(reason="sla_breach", severity="high")],
        status_updates=[],
        coordination_summary="Advisory summary.",
    )
    restored = FraudCaseWorkflowOutput.model_validate(output.model_dump())
    assert restored.coordination_summary == "Advisory summary."
