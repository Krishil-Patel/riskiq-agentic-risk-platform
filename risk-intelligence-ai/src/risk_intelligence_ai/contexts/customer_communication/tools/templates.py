from __future__ import annotations

from risk_intelligence_ai.contexts.customer_communication.domain.models import (
    ApprovedTemplate,
    CommunicationChannel,
    SanitizedCaseSummary,
)
from risk_intelligence_ai.contexts.customer_communication.graph.nodes._deps import (
    get_audit_logger,
    get_template_repository,
)
from risk_intelligence_ai.shared.security.tool_allowlist import is_customer_comm_tool_allowed


def get_approved_template(
    *,
    channel: CommunicationChannel,
    language: str,
    template_id: str | None = None,
    case_id: str | None = None,
    case_summary: SanitizedCaseSummary | None = None,
) -> ApprovedTemplate:
    """Load an approved communication template for the requested channel and language."""
    if not is_customer_comm_tool_allowed("get_approved_template"):
        raise PermissionError("get_approved_template is not allowlisted")

    template = get_template_repository().resolve_template(
        channel=channel,
        language=language,
        template_id=template_id,
        case_summary=case_summary,
    )

    if case_id is not None:
        get_audit_logger().log(
            case_id,
            "customer_comm_tool",
            payload={
                "tool": "get_approved_template",
                "template_id": template.template_id,
                "channel": channel,
                "language": language,
            },
        )

    return template
