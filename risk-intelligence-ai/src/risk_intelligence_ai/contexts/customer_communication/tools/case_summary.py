from __future__ import annotations

from risk_intelligence_ai.contexts.customer_communication.domain.models import SanitizedCaseSummary
from risk_intelligence_ai.contexts.customer_communication.graph.nodes._deps import (
    get_audit_logger,
    get_case_repository,
    get_draft_repository,
)
from risk_intelligence_ai.contexts.customer_communication.tools._helpers import (
    build_activity_summary,
    build_transaction_summaries,
    default_contact_reason,
    default_requested_action,
    map_adjudication_outcome,
)
from risk_intelligence_ai.shared.customer.profile import customer_greeting_name as resolve_customer_greeting_name
from risk_intelligence_ai.shared.security.tool_allowlist import is_customer_comm_tool_allowed


def _require_approved_adjudication(case_id: str) -> dict:
    adjudication = get_draft_repository().get_adjudication(case_id)
    if adjudication is None:
        raise ValueError(f"Adjudication not found for case: {case_id}")

    review_status = str(adjudication.get("review_status", "")).strip().lower()
    if review_status != "approved":
        raise ValueError(
            f"Case {case_id} is not approved for customer contact "
            f"(review_status={review_status or 'unknown'})"
        )

    outcome = str(adjudication.get("outcome", "")).strip().lower()
    if outcome != "approve":
        raise ValueError(
            f"Case {case_id} adjudication outcome does not require customer contact "
            f"(outcome={outcome or 'unknown'})"
        )

    return adjudication


def get_case_summary(
    case_id: str,
    *,
    customer_greeting_name: str | None = None,
) -> SanitizedCaseSummary:
    """Load and sanitize adjudicated case context for customer-facing communication."""
    if not is_customer_comm_tool_allowed("get_case_summary"):
        raise PermissionError("get_case_summary is not allowlisted")

    adjudication = _require_approved_adjudication(case_id)
    case_row = get_case_repository().get_workflow_case(case_id)
    transactions = get_case_repository().fetch_customer_history(case_id)

    greeting = resolve_customer_greeting_name(
        first_name=case_row.get("customer_first_name"),
        last_name=case_row.get("customer_last_name"),
    )
    if customer_greeting_name is not None:
        greeting = customer_greeting_name.strip() or greeting

    feedback = adjudication.get("feedback")
    requested_action = default_requested_action()
    if isinstance(feedback, str) and feedback.strip():
        requested_action = feedback.strip()

    summary = SanitizedCaseSummary(
        case_id=case_id,
        customer_greeting_name=greeting,
        customer_email=case_row.get("customer_email"),
        activity_summary=build_activity_summary(transactions),
        adjudicated_outcome=map_adjudication_outcome(str(adjudication.get("outcome"))),
        contact_reason=default_contact_reason(),
        requested_action=requested_action,
        transaction_summaries=build_transaction_summaries(transactions),
    )

    get_audit_logger().log(
        case_id,
        "customer_comm_tool",
        payload={
            "tool": "get_case_summary",
            "adjudicated_outcome": summary.adjudicated_outcome,
            "transaction_count": len(transactions),
        },
    )

    return summary
