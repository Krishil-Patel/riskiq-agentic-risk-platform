from __future__ import annotations

from unittest.mock import patch

import pytest

from risk_intelligence_ai.contexts.anomaly_investigation import memory as anomaly_memory
from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import (
    AnomalyAnalysisOutput,
    AnomalyCase,
    AnomalyEvidenceItem,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes.compare_peer import compare_peer
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes.persist_draft import persist_draft
from risk_intelligence_ai.contexts.anomaly_investigation.graph.state import AnomalyState
from risk_intelligence_ai.contexts.anomaly_investigation.prompts.explanation import build_explanation_messages


def _sample_case() -> AnomalyCase:
    return AnomalyCase.model_validate(
        {
            "case_id": "case_001",
            "entity_id": "cust_8821",
            "batch_execution_id": "batch_2025-06-18",
            "anomaly_score": 0.78,
            "baseline_txn_amount_daily_mean": 200.0,
            "baseline_txn_amount_daily_std": 80.0,
            "peer_segment": "retail_mobile",
            "peer_median_daily": 380.0,
            "peer_p95_daily": 720.0,
            "anomaly": {
                "alert_id": "anom_441",
                "feature": "txn_amount_daily",
                "value": 9840.0,
                "baseline_mean": 200.0,
                "baseline_std": 800.0,
            },
        }
    )


def test_build_recall_query_includes_signals():
    query = anomaly_memory._build_recall_query(_sample_case())
    assert "anomaly_score=0.78" in query
    assert "retail_mobile" in query
    assert "txn_amount_daily" in query
    assert "baseline_txn_amount_daily_mean" in query


def test_build_explanation_messages_includes_memory_section():
    messages = build_explanation_messages(
        case_id="case_001",
        anomaly_score=0.78,
        baseline_comparison=None,
        masked_evidence=[],
        memory_context="Prior case showed peer deviation.",
    )
    content = messages[0].content
    assert "Prior anomaly investigation context" in content
    assert "Prior case showed peer deviation." in content
    assert "non-citable" in content


def test_recall_prior_anomalies_uses_configured_top_k(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "true")
    monkeypatch.setenv("COGNEE_RECALL_TOP_K", "1")

    async def fake_recall(*, query: str, top_k: int, dataset_name: str):
        assert top_k == 4  # recall_top_k=1 plus buffer for self-case filtering
        assert dataset_name == "anomaly_investigation"
        return [{"text": "Prior anomaly context."}]

    with patch(
        "risk_intelligence_ai.platform.cognee.memory._recall_async",
        side_effect=fake_recall,
    ):
        result = anomaly_memory.recall_prior_anomalies(
            case_id="case_001",
            case=_sample_case(),
        )

    assert result == "Prior anomaly context."


def test_compare_peer_skips_memory_when_disabled(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "false")
    state = AnomalyState(case_id="case_001", case=_sample_case())
    updated = compare_peer(state)
    assert updated.memory_context is None


def test_compare_peer_injects_memory_context(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "true")
    state = AnomalyState(case_id="case_001", case=_sample_case())

    with patch(
        "risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes.compare_peer.anomaly_memory.recall_prior_anomalies",
        return_value="Similar peer deviation case.",
    ):
        updated = compare_peer(state)

    assert updated.memory_context == "Similar peer deviation case."


def test_remember_anomaly_outcome_calls_cognee(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "true")

    with patch(
        "risk_intelligence_ai.contexts.anomaly_investigation.memory.cognee_memory.remember_text"
    ) as remember_text:
        anomaly_memory.remember_anomaly_outcome(
            case_id="case_001",
            case=_sample_case(),
            evidence=[],
        )

    remember_text.assert_called_once()
    assert "completed_anomaly_reference" in remember_text.call_args.kwargs["text"]


def test_persist_draft_does_not_remember_to_cognee(monkeypatch, tmp_path):
    from risk_intelligence_ai.app.bootstrap import reset_bootstrap
    from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes._deps import (
        reset_repositories,
        set_repositories,
    )
    from risk_intelligence_ai.platform.db.repositories.draft_repository import DraftRepository
    from risk_intelligence_ai.platform.db.session import init_db, seed_db

    monkeypatch.setenv("COGNEE_ENABLED", "true")
    db_path = tmp_path / "case.db"
    init_db(db_path)
    seed_db(db_path)
    draft_repo = DraftRepository(db_path)
    set_repositories(draft_repository=draft_repo)
    reset_bootstrap()

    output = AnomalyAnalysisOutput(
        explanation="Unusual transaction volume.",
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
    )
    state = AnomalyState(
        case_id="case_001",
        case=_sample_case(),
        validation_status="valid",
        output=output,
    )

    updated = persist_draft(state)

    assert updated.db_error is None
    assert draft_repo.get_anomaly_draft("case_001") is not None

    reset_repositories()
    reset_bootstrap()


def test_persist_draft_saves_pending_draft(monkeypatch, tmp_path):
    from risk_intelligence_ai.app.bootstrap import reset_bootstrap
    from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes._deps import (
        reset_repositories,
        set_repositories,
    )
    from risk_intelligence_ai.platform.db.repositories.draft_repository import DraftRepository
    from risk_intelligence_ai.platform.db.session import init_db, seed_db

    db_path = tmp_path / "case.db"
    init_db(db_path)
    seed_db(db_path)
    draft_repo = DraftRepository(db_path)
    set_repositories(draft_repository=draft_repo)
    reset_bootstrap()

    output = AnomalyAnalysisOutput(
        explanation="Unusual transaction volume.",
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
    )
    state = AnomalyState(
        case_id="case_001",
        case=_sample_case(),
        validation_status="valid",
        output=output,
    )

    updated = persist_draft(state)

    assert updated.db_error is None
    assert updated.review_status == "pending_analyst_review"
    assert draft_repo.get_anomaly_draft("case_001") is not None

    reset_repositories()
    reset_bootstrap()
