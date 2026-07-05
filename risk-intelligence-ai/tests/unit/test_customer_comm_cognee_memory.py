from __future__ import annotations

from unittest.mock import patch

from risk_intelligence_ai.contexts.customer_communication import memory as comm_memory
from risk_intelligence_ai.contexts.customer_communication.domain.models import (
    CustomerCommOutput,
    SanitizedCaseSummary,
)
from risk_intelligence_ai.contexts.customer_communication.graph.nodes.persist_draft import persist_draft
from risk_intelligence_ai.contexts.customer_communication.graph.nodes.select_template import select_template
from risk_intelligence_ai.contexts.customer_communication.graph.state import CustomerCommState
from risk_intelligence_ai.contexts.customer_communication.domain.models import ApprovedTemplate


def _sample_case_summary() -> SanitizedCaseSummary:
    return SanitizedCaseSummary(
        case_id="case_001",
        customer_greeting_name="Jordan",
        customer_email="jordan@example.com",
        activity_summary="Recent web payment activity was flagged for review.",
        adjudicated_outcome="verification_requested",
        contact_reason="Confirm whether recent activity was authorized.",
        requested_action="Please confirm whether you authorized the recent web payment.",
    )


def _sample_output() -> CustomerCommOutput:
    return CustomerCommOutput(
        template_id="verify-activity-v1",
        draft_body="Dear Jordan, please confirm recent activity.",
        channel="email",
        language="en",
        subject="Please verify recent activity",
        placeholders_filled={
            "customer_name": "Jordan",
            "activity_summary": "Recent web payment activity was flagged for review.",
            "requested_action": "Please confirm whether you authorized the recent web payment.",
        },
        review_status="approved",
    )


def test_build_recall_query_includes_template_and_outcome():
    query = comm_memory._build_recall_query(
        case_id="case_001",
        channel="email",
        language="en",
        template_id="verify-activity-v1",
        case_summary=_sample_case_summary(),
    )
    assert "template_id=verify-activity-v1" in query
    assert "adjudicated_outcome=verification_requested" in query
    assert "contact_reason=" in query


def test_recall_prior_comms_uses_configured_dataset(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "true")
    monkeypatch.setenv("COGNEE_CUSTOMER_COMM_DATASET", "customer_communication")

    async def fake_recall(*, query: str, top_k: int, dataset_name: str):
        assert dataset_name == "customer_communication"
        assert "verify-activity-v1" in query
        return [{"text": "Prior approved verify-activity email."}]

    with patch(
        "risk_intelligence_ai.platform.cognee.memory._recall_async",
        side_effect=fake_recall,
    ):
        recalled = comm_memory.recall_prior_comms(
            case_id="case_001",
            channel="email",
            language="en",
            template_id="verify-activity-v1",
            case_summary=_sample_case_summary(),
        )

    assert recalled == "Prior approved verify-activity email."


def test_remember_communication_outcome_masks_pii(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "true")

    state = CustomerCommState(
        case_id="case_001",
        case_summary=_sample_case_summary(),
        output=_sample_output(),
        review_status="approved",
    )

    with patch(
        "risk_intelligence_ai.contexts.customer_communication.memory.cognee_memory.remember_text"
    ) as remember_text:
        comm_memory.remember_communication_outcome(state)

    remember_text.assert_called_once()
    text = remember_text.call_args.kwargs["text"]
    assert "completed_communication_reference" in text
    assert "jordan@example.com" not in text


def test_persist_draft_remembers_without_blocking_sqlite(monkeypatch, tmp_path):
    from risk_intelligence_ai.app.bootstrap import reset_bootstrap
    from risk_intelligence_ai.contexts.customer_communication.graph.nodes._deps import (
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

    state = CustomerCommState(
        case_id="case_001",
        case_summary=_sample_case_summary(),
        review_status="approved",
        approver_id="biz-1",
        output=_sample_output(),
    )

    with patch(
        "risk_intelligence_ai.contexts.customer_communication.graph.nodes.persist_draft.comm_memory.remember_communication_outcome",
        side_effect=RuntimeError("cognee down"),
    ):
        updated = persist_draft(state)

    assert updated.db_error is None
    assert draft_repo.get_customer_comm_draft("case_001") is not None
    assert any("Cognee remember skipped" in warning for warning in updated.warnings)

    reset_repositories()
    reset_bootstrap()


def test_select_template_keeps_approved_template_when_recall_fails(tmp_db):
    from risk_intelligence_ai.contexts.customer_communication.graph.nodes._deps import (
        reset_repositories,
        set_repositories,
    )
    from risk_intelligence_ai.platform.db.repositories.audit_repository import AuditRepository
    from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger

    template = ApprovedTemplate(
        template_id="verify-activity-v1",
        channel="email",
        language="en",
        version="1",
        subject_template="Please verify recent activity",
        body_template="Dear {{customer_name}}, {{requested_action}}",
        allowed_placeholders=frozenset(["customer_name", "requested_action"]),
    )
    set_repositories(audit_logger=AuditLogger(AuditRepository(tmp_db["db_path"])))

    state = CustomerCommState(
        case_id="case_001",
        case_summary=_sample_case_summary(),
        comms_policy="Static policy text.",
        channel="email",
        language="en",
    )

    with (
        patch(
            "risk_intelligence_ai.contexts.customer_communication.graph.nodes.select_template.get_approved_template",
            return_value=template,
        ),
        patch(
            "risk_intelligence_ai.contexts.customer_communication.graph.nodes.select_template.augment_comms_policy_with_recall",
            side_effect=RuntimeError("event loop mismatch"),
        ),
    ):
        updated = select_template(state)

    assert updated.approved_template is not None
    assert updated.approved_template.template_id == "verify-activity-v1"
    assert updated.data_error is None
    assert any("Cognee recall skipped" in warning for warning in updated.warnings)

    reset_repositories()
