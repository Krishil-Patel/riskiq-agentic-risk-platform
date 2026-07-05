from __future__ import annotations

from risk_intelligence_ai.contexts.case_workflow.domain.models import (
    Escalation,
    FraudCaseWorkflowOutput,
    RoutingDecision,
    WorkflowCase,
)
from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.interfaces.api.investigate_helpers import build_investigate_response


def _sample_case() -> WorkflowCase:
    return WorkflowCase.model_validate(
        {
            "case_id": "case_001",
            "entity_id": "cust_8821",
            "risk_tier": "Tier4",
            "batch_execution_id": "batch_2025-06-18",
            "case_status": "escalated",
            "sla_due_at": "2025-06-19T14:00:00Z",
            "sla_tier": "Tier3",
            "evidence_status": "partial",
            "fraud_score": 0.91,
            "anomaly_score": 0.78,
        }
    )


def _sample_state() -> WorkflowState:
    routing = RoutingDecision(
        assigned_queue="fraud_critical",
        effective_tier="Tier4",
        sla_tier="Tier3",
        rule_id="ROUTE_TIER_QUEUE_V1",
        rationale="Routed to fraud_critical.",
    )
    return WorkflowState(
        case_id="case_001",
        case=_sample_case(),
        routing_decision=routing,
        escalations=[
            Escalation(
                reason="sla_breach",
                severity="high",
                message="Case overdue SLA.",
            )
        ],
        coordination_summary="Escalated due to SLA breach.",
        review_status="approved",
        adjudication_outcome="approve",
    )


def test_build_investigate_response_includes_memory_influence_summary():
    routing = _sample_state().routing_decision
    assert routing is not None
    state = _sample_state().model_copy(
        update={
            "memory_context": "Prior workflow for case_001 escalated SLA breach.",
            "memory_influence_note": "Prior SLA pattern informed escalation emphasis.",
            "output": FraudCaseWorkflowOutput(
                coordination_summary="Ready for adjudication.",
                routing_decision=routing,
                memory_influence_note="Prior SLA pattern informed escalation emphasis.",
            ),
        }
    )

    response = build_investigate_response(
        state,
        thread_id="thread-1",
        interrupted=True,
        review_status="pending_analyst_review",
    )

    assert response.memory_influence_summary is not None
    assert response.memory_influence_summary.startswith("Memory (advisory):")
    assert "Prior SLA pattern informed escalation emphasis." in response.memory_influence_summary
