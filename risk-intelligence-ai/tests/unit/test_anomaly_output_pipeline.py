from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import (
    AnomalyAnalysisOutput,
    AnomalyEvidenceItem,
    EvidenceItem,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes._helpers import (
    evidence_items_from_evidence,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes.assemble_output import (
    assemble_output,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes.validate_output import (
    validate_output,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.state import AnomalyState
from risk_intelligence_ai.shared.policies.citation_validator import validate_anomaly_citations


def test_validate_anomaly_citations_flags_missing():
    items = [
        AnomalyEvidenceItem(
            evidence_type="baseline_comparison",
            feature="txn_amount_daily",
            observation="Above baseline.",
            citation="evidences-baselines",
        ),
        AnomalyEvidenceItem(
            evidence_type="peer_comparison",
            feature="peer_stats",
            observation="Above peer range.",
            citation="missing-id",
        ),
    ]
    missing = validate_anomaly_citations(items, {"evidences-baselines"})
    assert missing == ["missing-id"]


def test_evidence_items_from_evidence_maps_kinds():
    evidence = [
        EvidenceItem(
            id="evidences-peer",
            source="peer",
            kind="peer_stats",
            payload={},
        )
    ]
    items = evidence_items_from_evidence(evidence)
    assert len(items) == 1
    assert items[0].evidence_type == "peer_comparison"
    assert items[0].citation == "evidences-peer"


def test_assemble_output_builds_analysis_output():
    state = AnomalyState(
        case_id="case_001",
        explanation="Behavior differs from baseline.",
        likely_cause_class="mixed_signals",
        confidence_qualitative="medium",
        evidence_items=[
            AnomalyEvidenceItem(
                evidence_type="baseline_comparison",
                feature="txn_amount_daily",
                observation="Above baseline.",
                citation="evidences-baselines",
            )
        ],
    )
    updated = assemble_output(state)

    assert updated.output is not None
    assert updated.output.explanation == "Behavior differs from baseline."
    assert updated.output.likely_cause_class == "mixed_signals"


def test_validate_output_accepts_valid_state():
    state = AnomalyState(
        case_id="case_001",
        evidence=[
            EvidenceItem(
                id="evidences-baselines",
                source="baseline",
                kind="baselines",
                payload={},
            )
        ],
        output=AnomalyAnalysisOutput(
            explanation="Unusual behavior requires analyst review.",
            likely_cause_class="mixed_signals",
            confidence_qualitative="medium",
            evidence=[
                AnomalyEvidenceItem(
                    evidence_type="baseline_comparison",
                    feature="txn_amount_daily",
                    observation="Above baseline.",
                    citation="evidences-baselines",
                )
            ],
        ),
    )
    updated = validate_output(state)
    assert updated.validation_status == "valid"


def test_validate_output_rejects_banned_phrases():
    state = AnomalyState(
        case_id="case_001",
        evidence=[
            EvidenceItem(
                id="evidences-baselines",
                source="baseline",
                kind="baselines",
                payload={},
            )
        ],
        explanation="This is fraud confirmed.",
        output=AnomalyAnalysisOutput(
            explanation="This is fraud confirmed.",
            likely_cause_class="possible_fraud",
            confidence_qualitative="high",
            evidence=[
                AnomalyEvidenceItem(
                    evidence_type="baseline_comparison",
                    feature="txn_amount_daily",
                    observation="Above baseline.",
                    citation="evidences-baselines",
                )
            ],
        ),
    )
    updated = validate_output(state)
    assert updated.validation_status == "invalid"
    assert any("Banned phrases" in err for err in updated.validation_errors)
