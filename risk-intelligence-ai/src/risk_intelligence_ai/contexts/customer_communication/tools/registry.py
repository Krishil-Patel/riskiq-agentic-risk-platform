from __future__ import annotations

from dataclasses import dataclass

from risk_intelligence_ai.contexts.customer_communication.domain.models import (
    ApprovedTemplate,
    CommunicationChannel,
    SanitizedCaseSummary,
)
from risk_intelligence_ai.contexts.customer_communication.tools import (
    case_summary as case_summary_tools,
    policy as policy_tools,
    templates as template_tools,
)
from risk_intelligence_ai.shared.security.tool_allowlist import is_customer_comm_tool_allowed

CUSTOMER_COMM_TOOL_ORDER: tuple[str, ...] = (
    "get_case_summary",
    "get_approved_template",
    "rag_comms_policy",
)


@dataclass(frozen=True)
class CustomerCommToolContext:
    case_summary: SanitizedCaseSummary
    approved_template: ApprovedTemplate
    comms_policy: str


def load_customer_comm_context(
    case_id: str,
    *,
    channel: CommunicationChannel,
    language: str,
    template_id: str | None = None,
    customer_greeting_name: str | None = None,
) -> CustomerCommToolContext:
    """Run allowlisted customer-communication tools in deterministic order."""
    for name in CUSTOMER_COMM_TOOL_ORDER:
        if not is_customer_comm_tool_allowed(name):
            raise PermissionError(f"{name} is not allowlisted")

    summary = case_summary_tools.get_case_summary(
        case_id,
        customer_greeting_name=customer_greeting_name,
    )
    template = template_tools.get_approved_template(
        channel=channel,
        language=language,
        template_id=template_id,
        case_id=case_id,
    )
    comms_policy = policy_tools.rag_comms_policy(
        case_id,
        channel=channel,
        language=language,
        template_id=template.template_id,
    )

    return CustomerCommToolContext(
        case_summary=summary,
        approved_template=template,
        comms_policy=comms_policy,
    )
