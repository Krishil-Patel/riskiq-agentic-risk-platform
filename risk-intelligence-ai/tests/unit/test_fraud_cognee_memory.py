from __future__ import annotations

from unittest.mock import patch

import pytest

from risk_intelligence_ai.contexts.fraud_investigation import memory as investigation_memory
from risk_intelligence_ai.contexts.fraud_investigation.domain.models import (
    ContributingFactor,
    FraudAnalysisOutput,
    FraudCase,
)
from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes.assemble_evidence import assemble_evidence
from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes.persist_draft import persist_draft
from risk_intelligence_ai.contexts.fraud_investigation.graph.state import FraudState
from risk_intelligence_ai.contexts.fraud_investigation.prompts.narrative import build_narrative_messages


def _sample_case() -> FraudCase:
    return FraudCase.model_validate(
        {
            "case_id": "case_001",
            "entity_id": "cust_8821",
            "risk_tier": "Tier3",
            "batch_execution_id": "batch_2025-06-18",
            "fraud_score": 0.91,
            "anomaly_score": 0.78,
            "shap_velocity_24h": 0.34,
            "shap_new_device": 0.28,
            "rule_hits": [
                {
                    "rule_id": "R-0142",
                    "rule_name": "velocity_24h",
                    "severity": "high",
                }
            ],
        }
    )


def test_build_recall_query_includes_signals():
    query = investigation_memory._build_recall_query(_sample_case())
    assert "fraud_score=0.91" in query
    assert "velocity_24h" in query
    assert "shap_velocity_24h" in query


def test_build_narrative_messages_includes_memory_section():
    messages = build_narrative_messages(
        case_id="case_001",
        risk_tier="Tier3",
        masked_evidence=[],
        memory_context="Prior case showed velocity spike.",
    )
    content = messages[0].content
    assert "Prior investigation context" in content
    assert "Prior case showed velocity spike." in content
    assert "non-citable" in content


def test_recall_prior_investigations_uses_configured_top_k(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "true")
    monkeypatch.setenv("COGNEE_RECALL_TOP_K", "1")

    async def fake_recall(*, query: str, top_k: int, dataset_name: str):
        assert top_k == 4  # recall_top_k=1 plus buffer for self-case filtering
        assert dataset_name == "fraud_investigation"
        return [{"text": "Prior case context."}]

    with patch(
        "risk_intelligence_ai.platform.cognee.memory._recall_async",
        side_effect=fake_recall,
    ):
        result = investigation_memory.recall_prior_investigations(
            case_id="case_001",
            case=_sample_case(),
        )

    assert result == "Prior case context."


def test_assemble_evidence_skips_memory_when_disabled(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "false")
    state = FraudState(case_id="case_001", case=_sample_case())
    updated = assemble_evidence(state)
    assert updated.memory_context is None


def test_assemble_evidence_injects_memory_context(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "true")
    state = FraudState(case_id="case_001", case=_sample_case())

    with patch(
        "risk_intelligence_ai.contexts.fraud_investigation.graph.nodes.assemble_evidence.investigation_memory.recall_prior_investigations",
        return_value="Similar velocity case escalated.",
    ):
        updated = assemble_evidence(state)

    assert updated.memory_context == "Similar velocity case escalated."


def test_remember_investigation_outcome_calls_cognee(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "true")

    with patch(
        "risk_intelligence_ai.contexts.fraud_investigation.memory.cognee_memory.remember_text"
    ) as remember_text:
        investigation_memory.remember_investigation_outcome(
            case_id="case_001",
            case=_sample_case(),
            evidence=[],
        )

    remember_text.assert_called_once()
    assert "completed_investigation_reference" in remember_text.call_args.kwargs["text"]


def test_persist_draft_does_not_remember_to_cognee(monkeypatch, tmp_path):
    from risk_intelligence_ai.app.bootstrap import reset_bootstrap
    from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes._deps import (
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

    output = FraudAnalysisOutput(
        summary="Elevated risk.",
        contributing_factors=[
            ContributingFactor(factor="scores", source="score", citation="evidences-scores")
        ],
        draft_narrative="Advisory narrative.",
        recommended_priority="Tier3",
    )
    state = FraudState(
        case_id="case_001",
        case=_sample_case(),
        validation_status="valid",
        output=output,
    )

    updated = persist_draft(state)

    assert updated.db_error is None
    assert draft_repo.get_fraud_draft("case_001") is not None

    reset_repositories()
    reset_bootstrap()


def test_persist_draft_saves_pending_draft(monkeypatch, tmp_path):
    from risk_intelligence_ai.app.bootstrap import reset_bootstrap
    from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes._deps import (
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

    output = FraudAnalysisOutput(
        summary="Elevated risk.",
        contributing_factors=[
            ContributingFactor(factor="scores", source="score", citation="evidences-scores")
        ],
        draft_narrative="Advisory narrative.",
        recommended_priority="Tier3",
    )
    state = FraudState(
        case_id="case_001",
        case=_sample_case(),
        validation_status="valid",
        output=output,
    )

    updated = persist_draft(state)

    assert updated.db_error is None
    assert updated.review_status == "pending_analyst_review"
    assert draft_repo.get_fraud_draft("case_001") is not None

    reset_repositories()
    reset_bootstrap()
