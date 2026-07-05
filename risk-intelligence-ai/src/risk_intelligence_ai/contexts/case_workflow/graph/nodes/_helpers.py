from __future__ import annotations

from datetime import datetime, timezone

from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import AnomalyAnalysisOutput
from risk_intelligence_ai.contexts.case_workflow.domain.models import (
    Escalation,
    EvidenceStatus,
    FraudCaseWorkflowOutput,
    MissingEvidenceItem,
    RoutingDecision,
    SlaSnapshot,
    WorkflowCase,
)
from risk_intelligence_ai.contexts.fraud_investigation.domain.models import FraudAnalysisOutput, RiskTier
from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes._helpers import score_to_tier

QUEUE_BY_TIER: dict[RiskTier, str] = {
    "Tier1": "fraud_standard",
    "Tier2": "fraud_elevated",
    "Tier3": "fraud_high",
    "Tier4": "fraud_critical",
}

FRAUD_DRAFT_THRESHOLD = 0.5
ANOMALY_DRAFT_THRESHOLD = 0.5


def build_sla_snapshot(
    sla_due_at: str,
    sla_tier: RiskTier,
    *,
    now: datetime | None = None,
) -> SlaSnapshot:
    reference = now or datetime.now(timezone.utc)
    due = datetime.fromisoformat(sla_due_at.replace("Z", "+00:00"))
    if due.tzinfo is None:
        due = due.replace(tzinfo=timezone.utc)
    hours_remaining = (due - reference).total_seconds() / 3600.0
    return SlaSnapshot(
        due_at=sla_due_at,
        tier=sla_tier,
        overdue=hours_remaining < 0,
        hours_remaining=round(hours_remaining, 2),
    )


def detect_missing_evidence(
    case: WorkflowCase,
    fraud_draft: FraudAnalysisOutput | None,
    anomaly_draft: AnomalyAnalysisOutput | None,
) -> list[MissingEvidenceItem]:
    missing: list[MissingEvidenceItem] = []

    if case.evidence_status == "missing":
        missing.append(
            MissingEvidenceItem(
                evidence_type="case_evidence",
                reason="Case evidence_status is missing",
            )
        )

    if fraud_draft is None and case.fraud_score >= FRAUD_DRAFT_THRESHOLD:
        missing.append(
            MissingEvidenceItem(
                evidence_type="fraud_analysis",
                reason=f"No fraud analysis draft (fraud_score={case.fraud_score:.2f})",
            )
        )

    if anomaly_draft is None and case.anomaly_score >= ANOMALY_DRAFT_THRESHOLD:
        missing.append(
            MissingEvidenceItem(
                evidence_type="anomaly_analysis",
                reason=f"No anomaly analysis draft (anomaly_score={case.anomaly_score:.2f})",
            )
        )

    return missing


def derive_evidence_status(
    case: WorkflowCase,
    missing: list[MissingEvidenceItem],
) -> EvidenceStatus:
    if case.evidence_status == "missing" or missing:
        return "partial" if case.evidence_status == "partial" or missing else "missing"
    return case.evidence_status


def route_case(
    case: WorkflowCase,
    fraud_draft: FraudAnalysisOutput | None,
) -> RoutingDecision:
    score_tier = score_to_tier(case.fraud_score)
    draft_tier = fraud_draft.recommended_priority if fraud_draft else case.risk_tier
    tier_order = {"Tier1": 1, "Tier2": 2, "Tier3": 3, "Tier4": 4}
    effective_tier = score_tier if tier_order[score_tier] >= tier_order[draft_tier] else draft_tier
    queue = QUEUE_BY_TIER[effective_tier]
    return RoutingDecision(
        assigned_queue=queue,
        effective_tier=effective_tier,
        sla_tier=case.sla_tier,
        rule_id="ROUTE_TIER_QUEUE_V1",
        rationale=(
            f"Routed to {queue} based on effective tier {effective_tier} "
            f"(fraud_score tier {score_tier}, advisory priority {draft_tier})."
        ),
    )


def check_escalations(case: WorkflowCase, sla: SlaSnapshot) -> list[Escalation]:
    escalations: list[Escalation] = []
    if sla.overdue:
        escalations.append(
            Escalation(
                reason="sla_breach",
                severity="high",
                message=f"Case overdue SLA due at {sla.due_at}",
            )
        )
    if case.case_status == "open" and case.risk_tier in {"Tier1", "Tier2"}:
        escalations.append(
            Escalation(
                reason="critical_tier_unassigned",
                severity="medium",
                message=f"Case {case.case_id} is {case.risk_tier} and still open",
            )
        )
    return escalations


def build_fallback_summary(state) -> str:
    routing = state.routing_decision.assigned_queue if state.routing_decision else "unassigned"
    missing_count = len(state.missing_evidence)
    escalation_count = len(state.escalations)
    return (
        f"Advisory coordination summary for case {state.case_id}. "
        f"Routed to {routing}. Missing evidence items: {missing_count}. "
        f"Escalations: {escalation_count}. Analyst adjudication required."
    )


def assemble_workflow_output(state) -> FraudCaseWorkflowOutput:
    summary = state.coordination_summary or build_fallback_summary(state)
    if state.routing_decision is None:
        raise ValueError("routing_decision is required to assemble workflow output")
    return FraudCaseWorkflowOutput(
        routing_decision=state.routing_decision,
        missing_evidence=state.missing_evidence,
        escalations=state.escalations,
        status_updates=state.status_updates,
        coordination_summary=summary,
        memory_influence_note=state.memory_influence_note,
    )
