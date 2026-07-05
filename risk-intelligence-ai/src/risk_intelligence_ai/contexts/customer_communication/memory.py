from __future__ import annotations

import os

from risk_intelligence_ai.contexts.customer_communication.domain.models import (
    CommunicationChannel,
    CustomerCommOutput,
    SanitizedCaseSummary,
)
from risk_intelligence_ai.contexts.customer_communication.graph.state import CustomerCommState
from risk_intelligence_ai.platform.cognee import lifecycle
from risk_intelligence_ai.platform.cognee import memory as cognee_memory

enabled = cognee_memory.enabled


def _dataset_name() -> str:
    return os.environ.get("COGNEE_CUSTOMER_COMM_DATASET", "customer_communication")


def _build_recall_query(
    *,
    case_id: str,
    channel: CommunicationChannel,
    language: str,
    template_id: str | None,
    case_summary: SanitizedCaseSummary | None = None,
) -> str:
    parts = [
        "Customer communication policy context:",
        f"case_id={case_id}",
        f"channel={channel}",
        f"language={language}",
    ]
    if template_id:
        parts.append(f"template_id={template_id}")
    if case_summary is not None:
        parts.append(f"adjudicated_outcome={case_summary.adjudicated_outcome}")
        parts.append(f"contact_reason={case_summary.contact_reason}")
    parts.append(f"exclude same case_id={case_id}")
    return ", ".join(parts)


def recall_prior_comms(
    *,
    case_id: str,
    channel: CommunicationChannel,
    language: str,
    template_id: str | None = None,
    case_summary: SanitizedCaseSummary | None = None,
    top_k: int | None = None,
) -> str | None:
    return cognee_memory.recall_prior(
        dataset_name=_dataset_name(),
        query=_build_recall_query(
            case_id=case_id,
            channel=channel,
            language=language,
            template_id=template_id,
            case_summary=case_summary,
        ),
        case_id=case_id,
        top_k=top_k,
    )


def _build_memory_content(*, state: CustomerCommState, output: CustomerCommOutput) -> dict:
    case_summary = state.case_summary
    body: dict = {
        "case_id": state.case_id,
        "template_id": output.template_id,
        "channel": output.channel,
        "language": state.language,
        "subject": output.subject,
        "placeholders_filled": output.placeholders_filled,
        "review_status": output.review_status,
        "status": "completed_communication_reference",
    }
    if case_summary is not None:
        body["adjudicated_outcome"] = case_summary.adjudicated_outcome
        body["contact_reason"] = case_summary.contact_reason
        body["requested_action"] = case_summary.requested_action
    return body


def remember_communication_outcome(state: CustomerCommState) -> None:
    if not enabled() or state.output is None:
        return
    payload = lifecycle.improve_memory_payload(
        dataset_name=_dataset_name(),
        case_id=state.case_id,
        agent_id=6,
        memory_type="episodic",
        source_label="Customer communication",
        content=_build_memory_content(state=state, output=state.output),
        approval_status=str(state.review_status or "approved"),
        lineage={"template_id": state.output.template_id},
        tags=["communication", state.output.channel],
        thread_id=state.thread_id,
    )
    lifecycle.remember_memory(payload)
