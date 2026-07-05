from __future__ import annotations

import uuid
from unittest.mock import patch

from langgraph.types import Command

from risk_intelligence_ai.contexts.model_validation.graph.state import ModelValidationState
from risk_intelligence_ai.platform.db.repositories.model_repository import ModelRepository


def test_model_validation_graph_runs_to_review_interrupt(model_validation_graph):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = model_validation_graph.invoke(
        ModelValidationState(
            model_version="payment_fraud_v4.2",
            experiment_id="exp_payment_fraud_v4_2",
            thread_id=thread_id,
        ),
        config,
    )
    state = ModelValidationState.model_validate(result)

    assert state.metrics is not None
    assert state.output is not None
    assert state.validation_status == "valid"
    assert state.failed_controls

    snapshot = model_validation_graph.get_state(config)
    assert snapshot.next == ("model_risk_review",)


def test_model_validation_hil_resume_approve_persists(model_validation_graph, tmp_db):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    model_validation_graph.invoke(
        ModelValidationState(
            model_version="payment_fraud_v4.2",
            experiment_id="exp_payment_fraud_v4_2",
            thread_id=thread_id,
        ),
        config,
    )

    result = model_validation_graph.invoke(
        Command(resume={"decision": "approve", "feedback": "Escalate to committee", "approver_id": "mr-1"}),
        config,
    )
    state = ModelValidationState.model_validate(result)

    assert state.review_status == "approved"
    draft = ModelRepository(tmp_db["db_path"]).get_validation_draft(
        "payment_fraud_v4.2", "exp_payment_fraud_v4_2"
    )
    assert draft is not None
    assert draft["review_status"] == "approved"


def test_model_validation_missing_model_sets_data_error(model_validation_graph):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = model_validation_graph.invoke(
        ModelValidationState(
            model_version="missing_model",
            experiment_id="missing_exp",
            thread_id=thread_id,
        ),
        config,
    )
    state = ModelValidationState.model_validate(result)

    assert state.data_error is not None
    assert state.output is None


def test_model_validation_llm_failure_uses_fallback(model_validation_graph, monkeypatch):
    monkeypatch.setenv("MAX_RETRIES", "0")
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    with patch(
        "risk_intelligence_ai.contexts.model_validation.graph.nodes.draft_evidence.run_narrator_agent",
        side_effect=RuntimeError("llm unavailable"),
    ):
        result = model_validation_graph.invoke(
            ModelValidationState(
                model_version="payment_fraud_v4.2",
                experiment_id="exp_payment_fraud_v4_2",
                thread_id=thread_id,
            ),
            config,
            interrupt_before=["model_risk_review"],
        )

    state = ModelValidationState.model_validate(result)
    assert state.use_fallback is True
    assert state.output is not None
    assert "# Model Validation Report" in state.output.evidence_pack
