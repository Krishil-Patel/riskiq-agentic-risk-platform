from __future__ import annotations

import uuid
from unittest.mock import patch

from langgraph.types import Command

from risk_intelligence_ai.contexts.customer_communication.domain.models import MessageDraft
from risk_intelligence_ai.contexts.customer_communication.graph.state import CustomerCommState
from risk_intelligence_ai.platform.db.repositories.draft_repository import DraftRepository


def _save_approved_adjudication(db_path, case_id: str) -> None:
    DraftRepository(db_path).save_adjudication(
        case_id,
        {
            "outcome": "approve",
            "review_status": "approved",
            "feedback": "Please confirm whether you authorized the recent web payment.",
            "run_id": "test-run",
        },
        updated_by="workflow-agent",
    )


def test_customer_comm_graph_runs_to_business_approval_interrupt(customer_comm_graph, tmp_db):
    _save_approved_adjudication(tmp_db["db_path"], "case_001")
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = customer_comm_graph.invoke(
        CustomerCommState(case_id="case_001", thread_id=thread_id),
        config,
    )
    state = CustomerCommState.model_validate(result)

    assert state.case_summary is not None
    assert state.approved_template is not None
    assert state.output is not None
    assert state.draft_body
    assert state.validation_status == "valid"
    assert "customer_name" in state.placeholders_filled

    snapshot = customer_comm_graph.get_state(config)
    assert snapshot.next == ("business_approval",)


def test_customer_comm_hil_resume_approve_persists(customer_comm_graph, tmp_db):
    _save_approved_adjudication(tmp_db["db_path"], "case_001")
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    customer_comm_graph.invoke(
        CustomerCommState(case_id="case_001", thread_id=thread_id),
        config,
    )

    result = customer_comm_graph.invoke(
        Command(resume={"decision": "approve", "feedback": "ready to send", "approver_id": "biz-1"}),
        config,
    )
    state = CustomerCommState.model_validate(result)

    assert state.review_status == "approved"
    assert state.approver_id == "biz-1"

    draft = DraftRepository(tmp_db["db_path"]).get_customer_comm_draft("case_001")
    assert draft is not None
    assert draft["draft_body"] == state.output.draft_body
    assert draft["template_id"] == state.output.template_id


def test_customer_comm_graph_missing_adjudication_sets_data_error(customer_comm_graph):
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = customer_comm_graph.invoke(
        CustomerCommState(case_id="case_001", thread_id=thread_id),
        config,
    )
    state = CustomerCommState.model_validate(result)

    assert state.data_error is not None
    assert "adjudication" in state.data_error.lower()
