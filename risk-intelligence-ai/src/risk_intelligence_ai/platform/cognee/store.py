from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import risk_intelligence_ai.app.settings  # noqa: F401
from risk_intelligence_ai.app.settings import resolve_env_path

INDEX_FILENAME = "memory_index.json"
EVENT_LOG_FILENAME = "memory_lifecycle_events.jsonl"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _storage_root() -> Path:
    try:
        root = resolve_env_path("SYSTEM_ROOT_DIRECTORY")
    except Exception:
        root = Path(".tmp") / "cognee"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _index_path() -> Path:
    return _storage_root() / INDEX_FILENAME


def _event_log_path() -> Path:
    return _storage_root() / EVENT_LOG_FILENAME


def _load_index() -> dict[str, dict[str, Any]]:
    path = _index_path()
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    if not isinstance(raw, dict):
        return {}
    return {str(key): value for key, value in raw.items() if isinstance(value, dict)}


def _save_index(index: dict[str, dict[str, Any]]) -> None:
    _index_path().write_text(json.dumps(index, indent=2, sort_keys=True), encoding="utf-8")


def upsert_memory_entry(entry: dict[str, Any]) -> dict[str, Any]:
    memory_id = str(entry.get("memory_id", "")).strip()
    if not memory_id:
        raise ValueError("memory_id is required")
    index = _load_index()
    existing = index.get(memory_id, {})
    now = _utc_now_iso()
    merged = {
        **existing,
        **entry,
        "memory_id": memory_id,
        "updated_at": now,
        "created_at": existing.get("created_at", now),
    }
    index[memory_id] = merged
    _save_index(index)
    return merged


def get_memory_entry(memory_id: str) -> dict[str, Any] | None:
    return _load_index().get(memory_id)


def list_memory_entries(
    *,
    dataset_name: str | None = None,
    case_id: str | None = None,
    entity_id: str | None = None,
    memory_type: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for entry in _load_index().values():
        if dataset_name and entry.get("dataset_name") != dataset_name:
            continue
        if case_id and entry.get("case_id") != case_id:
            continue
        if entity_id and entry.get("entity_id") != entity_id:
            continue
        if memory_type and entry.get("memory_type") != memory_type:
            continue
        if status and entry.get("status") != status:
            continue
        results.append(entry)
    results.sort(key=lambda item: str(item.get("updated_at", "")), reverse=True)
    return results


def mark_forgotten(
    *,
    dataset_name: str | None = None,
    case_id: str | None = None,
    entity_id: str | None = None,
    memory_type: str | None = None,
    reason: str | None = None,
) -> list[dict[str, Any]]:
    index = _load_index()
    updated: list[dict[str, Any]] = []
    now = _utc_now_iso()
    for memory_id, entry in index.items():
        if dataset_name and entry.get("dataset_name") != dataset_name:
            continue
        if case_id and entry.get("case_id") != case_id:
            continue
        if entity_id and entry.get("entity_id") != entity_id:
            continue
        if memory_type and entry.get("memory_type") != memory_type:
            continue
        entry = {
            **entry,
            "status": "forgotten",
            "forgotten_reason": reason,
            "updated_at": now,
        }
        index[memory_id] = entry
        updated.append(entry)
    if updated:
        _save_index(index)
    return updated


def reset_memory_store() -> dict[str, int]:
    entries = list(_load_index().values())
    _save_index({})
    _event_log_path().write_text("", encoding="utf-8")
    return {"forgotten_count": len(entries)}


def append_lifecycle_event(
    *,
    case_id: str,
    event_type: str,
    status: str,
    thread_id: str | None = None,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    event = {
        "id": f"{event_type}:{_utc_now_iso()}:{case_id}",
        "timestamp": _utc_now_iso(),
        "case_id": case_id,
        "event_type": event_type,
        "status": status,
        "thread_id": thread_id or (payload or {}).get("thread_id"),
        "result_count": (payload or {}).get("result_count"),
        "run_id": (payload or {}).get("run_id"),
        "error": (payload or {}).get("error"),
        "payload": payload or {},
    }
    with _event_log_path().open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event, sort_keys=True) + "\n")
    return event


def list_lifecycle_events(
    *,
    case_id: str | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    path = _event_log_path()
    if not path.exists():
        return []
    results: list[dict[str, Any]] = []
    for line in reversed(path.read_text(encoding="utf-8").splitlines()):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        if case_id and event.get("case_id") != case_id:
            continue
        results.append(event)
        if len(results) >= limit:
            break
    return results
