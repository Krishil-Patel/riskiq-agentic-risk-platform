from __future__ import annotations

import uuid
from unittest.mock import patch

from langgraph.types import Command

from risk_intelligence_ai.contexts.feature_analysis.graph.state import FeatureAnalysisState
from risk_intelligence_ai.platform.db.repositories.feature_repository import FeatureRepository


def test_feature_analysis_graph_runs_to_ml_review_interrupt(feature_analysis_graph):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = feature_analysis_graph.invoke(
        FeatureAnalysisState(
            feature_set="payment_risk_v3",
            publication_id="pub_2025_06_18",
            thread_id=thread_id,
        ),
        config,
    )
    state = FeatureAnalysisState.model_validate(result)

    assert state.feature_stats
    assert state.output is not None
    assert state.validation_status == "valid"
    assert state.candidate_features

    snapshot = feature_analysis_graph.get_state(config)
    assert snapshot.next == ("ml_review",)


def test_feature_analysis_hil_resume_approve_persists(feature_analysis_graph, tmp_db):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    feature_analysis_graph.invoke(
        FeatureAnalysisState(
            feature_set="payment_risk_v3",
            publication_id="pub_2025_06_18",
            thread_id=thread_id,
        ),
        config,
    )

    result = feature_analysis_graph.invoke(
        Command(resume={"decision": "approve", "feedback": "Review with FE owners", "approver_id": "ml-1"}),
        config,
    )
    state = FeatureAnalysisState.model_validate(result)

    assert state.review_status == "approved"
    draft = FeatureRepository(tmp_db["db_path"]).get_analysis_draft("payment_risk_v3", "pub_2025_06_18")
    assert draft is not None
    assert draft["review_status"] == "approved"


def test_feature_analysis_missing_feature_set_sets_data_error(feature_analysis_graph):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = feature_analysis_graph.invoke(
        FeatureAnalysisState(
            feature_set="missing_feature_set",
            publication_id="pub_missing",
            thread_id=thread_id,
        ),
        config,
    )
    state = FeatureAnalysisState.model_validate(result)

    assert state.data_error is not None
    assert state.output is None


def test_feature_analysis_llm_failure_uses_fallback(feature_analysis_graph, monkeypatch):
    monkeypatch.setenv("MAX_RETRIES", "0")
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    with patch(
        "risk_intelligence_ai.contexts.feature_analysis.graph.nodes.draft_docs.run_narrator_agent",
        side_effect=RuntimeError("llm unavailable"),
    ):
        result = feature_analysis_graph.invoke(
            FeatureAnalysisState(
                feature_set="payment_risk_v3",
                publication_id="pub_2025_06_18",
                thread_id=thread_id,
            ),
            config,
            interrupt_before=["ml_review"],
        )

    state = FeatureAnalysisState.model_validate(result)
    assert state.use_fallback is True
    assert state.output is not None
    assert "# Feature Drift Report" in state.output.documentation_md
