from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from risk_intelligence_ai.platform.cognee import memory as cognee_memory
from risk_intelligence_ai.platform.cognee.store import (
    append_lifecycle_event,
    list_memory_entries,
    mark_forgotten,
    reset_memory_store,
    upsert_memory_entry,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _compact_content(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, dict):
        summary_fields = {
            key: value
            for key, value in content.items()
            if key
            in {
                "case_id",
                "report_id",
                "forecast_run_id",
                "execution_id",
                "feature_set",
                "model_version",
                "summary",
                "narrative",
                "variance_summary",
                "coordination_summary",
                "recommendation",
                "review_status",
                "status",
            }
        }
        if summary_fields:
            return json.dumps(summary_fields, indent=2, sort_keys=True)
        return json.dumps(content, indent=2, sort_keys=True)
    return str(content)


def improve_memory_payload(
    *,
    dataset_name: str,
    case_id: str,
    agent_id: int | None,
    memory_type: str,
    source_label: str,
    content: Any,
    approval_status: str,
    entity_id: str | None = None,
    lineage: dict[str, Any] | None = None,
    tags: list[str] | None = None,
    thread_id: str | None = None,
) -> dict[str, Any]:
    memory_id = uuid.uuid4().hex
    compact = _compact_content(content)
    payload = {
        "memory_id": memory_id,
        "dataset_name": dataset_name,
        "case_id": case_id,
        "entity_id": entity_id,
        "agent_id": agent_id,
        "memory_type": memory_type,
        "source_label": source_label,
        "approval_status": approval_status,
        "summary": compact[:2000],
        "content": content,
        "lineage": lineage or {},
        "tags": tags or [],
        "created_at": _utc_now_iso(),
    }
    append_lifecycle_event(
        case_id=case_id,
        event_type="memory_improved",
        status="ok",
        thread_id=thread_id,
        payload={
            "operation": "improved",
            "dataset_name": dataset_name,
            "memory_id": memory_id,
            "memory_type": memory_type,
            "agent_id": agent_id,
            "summary": payload["summary"],
            "source_label": source_label,
            "thread_id": thread_id,
        },
    )
    return payload


def remember_memory(payload: dict[str, Any]) -> dict[str, Any]:
    dataset_name = str(payload.get("dataset_name") or "")
    case_id = str(payload.get("case_id") or "")
    memory_id = str(payload.get("memory_id") or "")
    memory_type = str(payload.get("memory_type") or "")
    entity_id = str(payload.get("entity_id") or "")
    if not dataset_name or not case_id or not memory_id:
        raise ValueError("memory payload missing dataset_name, case_id, or memory_id")

    superseded = mark_forgotten(
        dataset_name=dataset_name,
        case_id=case_id,
        entity_id=entity_id or None,
        memory_type=memory_type or None,
        reason="superseded by newer approved memory",
    )
    for entry in superseded:
        append_lifecycle_event(
            case_id=case_id,
            event_type="memory_forgotten",
            status="ok",
            payload={
                "operation": "forgotten",
                "dataset_name": dataset_name,
                "memory_id": entry.get("memory_id"),
                "memory_type": entry.get("memory_type"),
                "agent_id": entry.get("agent_id"),
                "reason": "superseded by newer approved memory",
                "summary": entry.get("summary"),
            },
        )

    serialized = json.dumps(payload, indent=2, sort_keys=True)
    upsert_memory_entry(
        {
            **payload,
            "status": "active",
            "serialized": serialized,
        }
    )
    thread_id = payload.get("thread_id")
    cognee_memory.remember_text(
        dataset_name=dataset_name,
        case_id=case_id,
        text=serialized,
    )
    append_lifecycle_event(
        case_id=case_id,
        event_type="memory_remembered",
        status="ok",
        thread_id=str(thread_id) if thread_id else None,
        payload={
            "operation": "remembered",
            "dataset_name": dataset_name,
            "memory_id": memory_id,
            "memory_type": payload.get("memory_type"),
            "agent_id": payload.get("agent_id"),
            "summary": payload.get("summary"),
            "source_label": payload.get("source_label"),
            "thread_id": thread_id,
        },
    )
    return payload


def recall_context(
    *,
    dataset_name: str,
    query: str,
    case_id: str,
    top_k: int | None = None,
    thread_id: str | None = None,
) -> str | None:
    context = cognee_memory.recall_prior(
        dataset_name=dataset_name,
        query=query,
        case_id=case_id,
        top_k=top_k,
    )
    append_lifecycle_event(
        case_id=case_id,
        event_type="memory_recalled",
        status="ok",
        thread_id=thread_id,
        payload={
            "operation": "recalled",
            "dataset_name": dataset_name,
            "memory_type": "reference",
            "result_count": 1 if context else 0,
            "query": query,
            "thread_id": thread_id,
        },
    )
    return context


def forget_memory(
    *,
    dataset_name: str | None = None,
    case_id: str | None = None,
    memory_type: str | None = None,
    reason: str,
    thread_id: str | None = None,
) -> dict[str, Any]:
    forgotten = mark_forgotten(
        dataset_name=dataset_name,
        case_id=case_id,
        memory_type=memory_type,
        reason=reason,
    )
    for entry in forgotten:
        append_lifecycle_event(
            case_id=str(entry.get("case_id") or case_id or "memory"),
            event_type="memory_forgotten",
            status="ok",
            thread_id=thread_id,
            payload={
                "operation": "forgotten",
                "dataset_name": entry.get("dataset_name"),
                "memory_id": entry.get("memory_id"),
                "memory_type": entry.get("memory_type"),
                "agent_id": entry.get("agent_id"),
                "reason": reason,
                "summary": entry.get("summary"),
                "thread_id": thread_id,
            },
        )
    return {"forgotten_count": len(forgotten), "entries": forgotten}


def seed_reference_dataset(
    *,
    dataset_name: str,
    case_id: str,
    agent_id: int,
    source_label: str,
    entries: list[dict[str, Any]],
    thread_id: str | None = None,
) -> list[dict[str, Any]]:
    remembered: list[dict[str, Any]] = []
    existing = list_memory_entries(dataset_name=dataset_name, case_id=case_id, status="active")
    if existing:
        return existing
    for entry in entries:
        entity_id = str(
            entry.get("policy_id")
            or entry.get("feature_name")
            or entry.get("template_id")
            or entry.get("metric")
            or uuid.uuid4().hex
        )
        payload = improve_memory_payload(
            dataset_name=dataset_name,
            case_id=case_id,
            agent_id=agent_id,
            memory_type="reference",
            source_label=source_label,
            content=entry,
            approval_status="reference_seeded",
            entity_id=entity_id,
            lineage={"seeded_at": _utc_now_iso()},
            tags=["reference", source_label],
            thread_id=thread_id,
        )
        remembered.append(remember_memory(payload))
    return remembered


def reset_demo_memory() -> dict[str, Any]:
    result = reset_memory_store()
    append_lifecycle_event(
        case_id="demo_memory",
        event_type="memory_reset",
        status="ok",
        thread_id="demo_memory",
        payload={"operation": "forgotten", "reason": "demo reset", **result},
    )
    return result
