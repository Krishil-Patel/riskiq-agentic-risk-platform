from __future__ import annotations

from risk_intelligence_ai.contexts.customer_communication import memory as comm_memory
from risk_intelligence_ai.contexts.customer_communication.domain.models import (
    CommunicationChannel,
    SanitizedCaseSummary,
)
from risk_intelligence_ai.contexts.customer_communication.graph.nodes._deps import (
    get_audit_logger,
    get_policy_repository,
)
from risk_intelligence_ai.platform.cognee.config import dataset_registry
from risk_intelligence_ai.platform.cognee.lifecycle import recall_context
from risk_intelligence_ai.shared.security.tool_allowlist import is_customer_comm_tool_allowed

CUSTOMER_COMMS_POLICY_ID = "customer_comms_v1"


def load_static_comms_policy() -> str:
    policy_text = get_policy_repository().get_policy_text(CUSTOMER_COMMS_POLICY_ID)
    if not policy_text:
        raise ValueError("No customer communication policy text is configured")
    return policy_text


def augment_comms_policy_with_recall(
    policy_text: str,
    *,
    case_id: str,
    channel: CommunicationChannel,
    language: str,
    template_id: str | None = None,
    case_summary: SanitizedCaseSummary | None = None,
) -> str:
    if not is_customer_comm_tool_allowed("rag_comms_policy"):
        raise PermissionError("rag_comms_policy is not allowlisted")

    reference_guidance = (
        recall_context(
            dataset_name=dataset_registry()["customer_comms_policy"],
            query=f"Customer communication policy for channel={channel}, language={language}, template_id={template_id}, contact_reason={case_summary.contact_reason if case_summary else ''}",
            case_id=case_id,
        )
        or policy_text
    )
    sections = [f"Reference guidance:\n{reference_guidance}"]
    recalled = comm_memory.recall_prior_comms(
        case_id=case_id,
        channel=channel,
        language=language,
        template_id=template_id,
        case_summary=case_summary,
    )
    if recalled:
        get_audit_logger().log(
            case_id,
            "customer_comm_memory_recalled",
            payload={
                "status": "ok",
                "result_count": 1,
                "channel": channel,
                "template_id": template_id,
            },
        )
        sections.append(f"Recalled communication guidance:\n{recalled}")

    combined = "\n\n".join(section for section in sections if section.strip())
    get_audit_logger().log(
        case_id,
        "customer_comm_tool",
        payload={
            "tool": "rag_comms_policy",
            "policy_id": CUSTOMER_COMMS_POLICY_ID,
            "channel": channel,
            "language": language,
            "template_id": template_id,
            "recall_enabled": comm_memory.enabled(),
            "recall_phase": "post_template",
        },
    )
    return combined


def rag_comms_policy(
    case_id: str,
    *,
    channel: CommunicationChannel,
    language: str,
    template_id: str | None = None,
    case_summary: SanitizedCaseSummary | None = None,
) -> str:
    """Load static policy, optionally augmented with recalled guidance."""
    static_policy = load_static_comms_policy()
    if template_id is None:
        get_audit_logger().log(
            case_id,
            "customer_comm_tool",
            payload={
                "tool": "rag_comms_policy",
                "policy_id": CUSTOMER_COMMS_POLICY_ID,
                "channel": channel,
                "language": language,
                "template_id": None,
                "recall_enabled": comm_memory.enabled(),
                "recall_phase": "static_only",
            },
        )
        return static_policy

    return augment_comms_policy_with_recall(
        static_policy,
        case_id=case_id,
        channel=channel,
        language=language,
        template_id=template_id,
        case_summary=case_summary,
    )
