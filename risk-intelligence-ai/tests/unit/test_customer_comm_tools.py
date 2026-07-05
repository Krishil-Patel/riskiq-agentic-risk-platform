from __future__ import annotations

from unittest.mock import patch

import pytest

from risk_intelligence_ai.contexts.customer_communication.graph.nodes._deps import (
    get_draft_repository,
    reset_repositories,
)
from risk_intelligence_ai.contexts.customer_communication.tools import (
    get_approved_template,
    get_case_summary,
    load_customer_comm_context,
    rag_comms_policy,
)
from risk_intelligence_ai.platform.db.repositories.template_repository import TemplateRepository
from risk_intelligence_ai.shared.security.tool_allowlist import ALLOWED_CUSTOMER_COMM_TOOLS


@pytest.fixture(autouse=True)
def _reset_customer_comm_repositories():
    reset_repositories()
    yield
    reset_repositories()


def _save_approved_adjudication(case_id: str, *, feedback: str | None = None) -> None:
    get_draft_repository().save_adjudication(
        case_id,
        {
            "outcome": "approve",
            "review_status": "approved",
            "feedback": feedback,
            "run_id": "test-run",
        },
        updated_by="workflow-agent",
    )


def test_customer_comm_tool_allowlist_matches_spec_tools() -> None:
    assert ALLOWED_CUSTOMER_COMM_TOOLS == frozenset({
        "get_approved_template",
        "get_case_summary",
        "rag_comms_policy",
    })


def test_get_approved_template_resolves_default_email_template() -> None:
    template = get_approved_template(channel="email", language="en")

    assert template.template_id == "verify-activity-v1"
    assert template.channel == "email"
    assert "customer_name" in template.allowed_placeholders


def test_get_approved_template_rejects_channel_mismatch() -> None:
    with pytest.raises(ValueError, match="channel"):
        get_approved_template(
            channel="sms",
            language="en",
            template_id="verify-activity-v1",
        )


def test_get_case_summary_requires_approved_adjudication(tmp_db) -> None:
    with pytest.raises(ValueError, match="Adjudication not found"):
        get_case_summary("case_001")


def test_get_case_summary_returns_sanitized_context(tmp_db) -> None:
    _save_approved_adjudication("case_001", feedback="Please confirm the recent web payment.")

    summary = get_case_summary("case_001")

    assert summary.case_id == "case_001"
    assert summary.customer_greeting_name == "Jordan"
    assert summary.customer_email == "jordan.miller@example.com"
    assert summary.adjudicated_outcome == "verification_requested"
    assert "recent payment" in summary.activity_summary.lower()
    assert "shap" not in summary.activity_summary.lower()
    assert len(summary.transaction_summaries) == 3
    assert summary.transaction_summaries[0].amount_display.startswith("$")
    assert summary.requested_action == "Please confirm the recent web payment."


def test_get_case_summary_allows_greeting_override(tmp_db) -> None:
    _save_approved_adjudication("case_001")

    summary = get_case_summary("case_001", customer_greeting_name="Alex")

    assert summary.customer_greeting_name == "Alex"


def test_rag_comms_policy_without_template_returns_static_only(tmp_db) -> None:
    policy = rag_comms_policy("case_001", channel="email", language="en")

    assert "approved template" in policy.lower()
    assert "never reveal rules" in policy.lower()
    assert "Recalled communication guidance" not in policy


def test_rag_comms_policy_with_template_can_include_recall(monkeypatch, tmp_db) -> None:
    monkeypatch.setenv("COGNEE_ENABLED", "true")

    with patch(
        "risk_intelligence_ai.contexts.customer_communication.tools.policy.comm_memory.recall_prior_comms",
        return_value="Prior verify-activity email phrasing.",
    ):
        policy = rag_comms_policy(
            "case_001",
            channel="email",
            language="en",
            template_id="verify-activity-v1",
        )

    assert "Recalled communication guidance" in policy
    assert "Prior verify-activity email phrasing." in policy


def test_load_customer_comm_context_composes_all_tools(tmp_db) -> None:
    _save_approved_adjudication("case_001")

    context = load_customer_comm_context(
        "case_001",
        channel="email",
        language="en",
    )

    assert context.case_summary.case_id == "case_001"
    assert context.approved_template.template_id == "verify-activity-v1"
    assert "approved template" in context.comms_policy.lower()


def test_template_repository_lists_channel_specific_templates() -> None:
    repo = TemplateRepository()
    sms_templates = repo.list_templates(channel="sms", language="en")

    assert len(sms_templates) == 1
    assert sms_templates[0].template_id == "verify-activity-sms-v1"
