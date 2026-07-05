from __future__ import annotations

from unittest.mock import patch

from risk_intelligence_ai.contexts.case_workflow import memory as workflow_memory
from risk_intelligence_ai.contexts.case_workflow.domain.models import (
    Escalation,
    RoutingDecision,
    WorkflowCase,
)
from risk_intelligence_ai.contexts.case_workflow.graph.nodes.preflight import preflight
from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.contexts.case_workflow.prompts.coordinator import build_coordinator_messages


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


def test_build_recall_query_includes_signals():
    state = _sample_state()
    query = workflow_memory._build_recall_query(case=_sample_case(), state=state)
    assert "fraud_score=0.91" in query
    assert "fraud_critical" in query
    assert "sla_breach" in query


def test_build_remember_text_includes_completed_status():
    text = workflow_memory._build_remember_text(_sample_state())
    assert "completed_workflow_reference" in text
    assert "Escalated due to SLA breach." in text


def test_recall_prior_workflows_uses_configured_dataset(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "true")
    monkeypatch.setenv("COGNEE_WORKFLOW_MEMORY_DATASET", "workflow_coordination")

    async def fake_recall(*, query: str, top_k: int, dataset_name: str):
        assert dataset_name == "workflow_coordination"
        return [{"text": "Prior workflow context."}]

    state = _sample_state()
    with patch(
        "risk_intelligence_ai.platform.cognee.memory._recall_async",
        side_effect=fake_recall,
    ):
        result = workflow_memory.recall_prior_workflows(
            case_id="case_001",
            case=_sample_case(),
            state=state,
        )

    assert result == "Prior workflow context."


def test_remember_workflow_outcome_calls_cognee(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "true")
    state = _sample_state()

    with patch(
        "risk_intelligence_ai.contexts.case_workflow.memory.cognee_memory.remember_text"
    ) as remember_text:
        workflow_memory.remember_workflow_outcome(state)

    remember_text.assert_called_once()
    assert remember_text.call_args.kwargs["case_id"] == "case_001"
    assert remember_text.call_args.kwargs["dataset_name"] == "workflow_coordination"


def test_build_coordinator_messages_includes_memory_section():
    state = _sample_state().model_copy(
        update={"memory_context": "Prior approved workflow escalated SLA breach."}
    )
    messages = build_coordinator_messages(state)
    human_content = messages[1].content
    assert "Prior workflow context" in human_content
    assert "Prior approved workflow escalated SLA breach." in human_content
    assert "non-citable" in human_content


def test_build_coordinator_messages_instructs_memory_influence_note():
    state = _sample_state().model_copy(
        update={"memory_context": "Prior case_001 workflow escalated SLA breach."}
    )
    messages = build_coordinator_messages(state)
    system_content = messages[0].content
    assert "memory_influence_note" in system_content
    assert "Do not cite memory as evidence" in system_content


def test_build_memory_influence_summary_extracts_case_from_recall():
    from risk_intelligence_ai.platform.cognee.influence import build_memory_influence_summary

    summary = build_memory_influence_summary(
        memory_context="Prior approved workflow for case_001 with SLA breach.",
    )
    assert summary is not None
    assert "case_001" in summary
    assert summary.startswith("Memory (advisory):")


def test_assemble_workflow_output_includes_memory_influence_note():
    from risk_intelligence_ai.contexts.case_workflow.graph.nodes._helpers import assemble_workflow_output

    state = _sample_state().model_copy(
        update={
            "memory_influence_note": "Prior SLA pattern informed escalation emphasis.",
        }
    )
    output = assemble_workflow_output(state)
    assert output.memory_influence_note == "Prior SLA pattern informed escalation emphasis."


def test_run_coordinator_fallback_sets_memory_influence_note(monkeypatch):
    from risk_intelligence_ai.contexts.case_workflow.graph.nodes.run_coordinator import run_coordinator

    monkeypatch.setenv("LLM_KILL_SWITCH", "true")
    state = _sample_state().model_copy(
        update={"memory_context": "Prior workflow for case_001 escalated SLA breach."}
    )
    updated = run_coordinator(state)
    assert updated.memory_influence_note is not None
    assert "case_001" in updated.memory_influence_note


def test_preflight_injects_memory_context(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "true")

    with (
        patch(
            "risk_intelligence_ai.contexts.case_workflow.graph.nodes.preflight.load_workflow_case",
            return_value=_sample_case(),
        ),
        patch(
            "risk_intelligence_ai.contexts.case_workflow.graph.nodes.preflight.load_fraud_draft",
            return_value=None,
        ),
        patch(
            "risk_intelligence_ai.contexts.case_workflow.graph.nodes.preflight.load_anomaly_draft",
            return_value=None,
        ),
        patch(
            "risk_intelligence_ai.contexts.case_workflow.graph.nodes.preflight.update_case_status",
            return_value={"field": "case_status", "old_value": "open", "new_value": "in_progress", "updated_by": "workflow-agent"},
        ),
        patch(
            "risk_intelligence_ai.contexts.case_workflow.graph.nodes.preflight.request_evidence",
            return_value={"field": "evidence_request", "old_value": None, "new_value": "case_evidence", "updated_by": "workflow-agent"},
        ),
        patch(
            "risk_intelligence_ai.contexts.case_workflow.graph.nodes.preflight.workflow_memory.recall_prior_workflows",
            return_value="Similar SLA breach workflow.",
        ),
    ):
        updated = preflight(WorkflowState(case_id="case_001"))

    assert updated.memory_context == "Similar SLA breach workflow."


def test_persist_workflow_remembers_upstream_on_approval(monkeypatch, tmp_path):
    from risk_intelligence_ai.app.bootstrap import reset_bootstrap
    from risk_intelligence_ai.contexts.case_workflow.graph.nodes._deps import (
        reset_repositories,
        set_repositories,
    )
    from risk_intelligence_ai.contexts.case_workflow.graph.nodes.persist_workflow import persist_workflow
    from risk_intelligence_ai.contexts.fraud_investigation.domain.models import (
        ContributingFactor,
        FraudAnalysisOutput,
    )
    from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import (
        AnomalyAnalysisOutput,
        AnomalyEvidenceItem,
    )
    from risk_intelligence_ai.contexts.case_workflow.domain.models import FraudCaseWorkflowOutput
    from risk_intelligence_ai.platform.db.repositories.draft_repository import DraftRepository
    from risk_intelligence_ai.platform.db.session import init_db, seed_db

    monkeypatch.setenv("COGNEE_ENABLED", "true")
    db_path = tmp_path / "case.db"
    init_db(db_path)
    seed_db(db_path)
    draft_repo = DraftRepository(db_path)
    set_repositories(draft_repository=draft_repo)
    reset_bootstrap()

    state = _sample_state().model_copy(
        update={
            "output": FraudCaseWorkflowOutput(
                coordination_summary="Ready for adjudication.",
                routing_decision=_sample_state().routing_decision,
                missing_evidence=[],
                escalations=_sample_state().escalations,
                status_updates=[],
            ),
            "fraud_draft": FraudAnalysisOutput(
                summary="Elevated risk.",
                contributing_factors=[
                    ContributingFactor(
                        factor="scores",
                        source="score",
                        citation="evidences-scores",
                    )
                ],
                draft_narrative="Advisory narrative.",
                recommended_priority="Tier3",
            ),
            "anomaly_draft": AnomalyAnalysisOutput(
                explanation="Peer deviation observed.",
                likely_cause_class="valid_unusual_behavior",
                confidence_qualitative="medium",
                evidence=[
                    AnomalyEvidenceItem(
                        evidence_type="anomaly_dimension",
                        feature="txn_amount_daily",
                        observation="Amount exceeds peer p95.",
                        citation="evidences-anomaly",
                    )
                ],
            ),
        }
    )

    with (
        patch(
            "risk_intelligence_ai.contexts.case_workflow.graph.nodes.persist_workflow.workflow_memory.remember_workflow_outcome",
        ),
        patch(
            "risk_intelligence_ai.contexts.case_workflow.graph.nodes.persist_workflow.investigation_memory.remember_approved_draft",
        ) as remember_fraud,
        patch(
            "risk_intelligence_ai.contexts.case_workflow.graph.nodes.persist_workflow.anomaly_memory.remember_approved_draft",
        ) as remember_anomaly,
    ):
        persist_workflow(state)

    remember_fraud.assert_called_once()
    remember_anomaly.assert_called_once()

    reset_repositories()
    reset_bootstrap()
