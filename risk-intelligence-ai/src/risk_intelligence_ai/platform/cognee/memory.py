from __future__ import annotations

import asyncio
import json
import os
import threading
from typing import Any

import risk_intelligence_ai.app.settings  # noqa: F401 — load .env
from risk_intelligence_ai.app.settings import resolve_env_path
from risk_intelligence_ai.platform.cognee.store import get_memory_entry

_loop_lock = threading.Lock()
_bg_loop: asyncio.AbstractEventLoop | None = None
_bg_thread: threading.Thread | None = None


def _ensure_bg_loop() -> asyncio.AbstractEventLoop:
    global _bg_loop, _bg_thread
    with _loop_lock:
        if _bg_loop is None:
            loop = asyncio.new_event_loop()
            thread = threading.Thread(target=loop.run_forever, name="cognee-async", daemon=True)
            thread.start()
            _bg_loop = loop
            _bg_thread = thread
        return _bg_loop


def _run_async(coro):
    loop = _ensure_bg_loop()
    future = asyncio.run_coroutine_threadsafe(coro, loop)
    return future.result()


def _is_missing_dataset_error(exc: Exception) -> bool:
    message = str(exc).lower()
    return "datasetnotfound" in message or "no datasets found" in message


def _recall_with_bootstrap(
    *,
    query: str,
    fetch_top_k: int,
    dataset_name: str,
    case_id: str,
) -> list[Any]:
    try:
        return _run_async(_recall_async(query=query, top_k=fetch_top_k, dataset_name=dataset_name))
    except Exception as exc:
        if not _is_missing_dataset_error(exc):
            raise
        from risk_intelligence_ai.platform.cognee.bootstrap import auto_bootstrap_enabled, bootstrap_dataset

        if not auto_bootstrap_enabled() or not bootstrap_dataset(dataset_name, case_id=case_id):
            raise
        return _run_async(_recall_async(query=query, top_k=fetch_top_k, dataset_name=dataset_name))


def enabled() -> bool:
    return os.environ.get("COGNEE_ENABLED", "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def recall_top_k() -> int:
    return max(1, int(os.environ.get("COGNEE_RECALL_TOP_K", "1")))


def memory_context_max_chars() -> int:
    return max(500, int(os.environ.get("COGNEE_MEMORY_CONTEXT_MAX_CHARS", "4000")))


def truncate_memory_context(text: str | None) -> str | None:
    if not text:
        return text
    limit = memory_context_max_chars()
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "\n\n[memory context truncated]"


def ensure_storage_paths() -> None:
    if "SYSTEM_ROOT_DIRECTORY" in os.environ:
        resolved = resolve_env_path("SYSTEM_ROOT_DIRECTORY")
        resolved.mkdir(parents=True, exist_ok=True)
        os.environ["SYSTEM_ROOT_DIRECTORY"] = str(resolved)


def _extract_recall_text(item: Any) -> str | None:
    if item is None:
        return None
    if hasattr(item, "text") and isinstance(item.text, str) and item.text.strip():
        return _memory_record_text(item.text)
    if hasattr(item, "content") and isinstance(item.content, str) and item.content.strip():
        return _memory_record_text(item.content)
    if hasattr(item, "answer") and isinstance(item.answer, str) and item.answer.strip():
        question = getattr(item, "question", "")
        if question:
            return f"Question: {question}\nAnswer: {item.answer}"
        return item.answer
    if isinstance(item, dict):
        for key in ("text", "content", "answer", "draft_narrative", "summary", "explanation"):
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                return _memory_record_text(value)
    return None


def _extract_raw_text(item: Any) -> str | None:
    if item is None:
        return None
    if hasattr(item, "text") and isinstance(item.text, str) and item.text.strip():
        return item.text
    if hasattr(item, "content") and isinstance(item.content, str) and item.content.strip():
        return item.content
    if isinstance(item, dict):
        for key in ("text", "content", "answer", "draft_narrative", "summary", "explanation"):
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                return value
    return None


def _parse_memory_record(value: str) -> dict[str, Any] | None:
    stripped = value.strip()
    if not stripped.startswith("{"):
        return None
    try:
        parsed = json.loads(stripped)
    except json.JSONDecodeError:
        return None
    if not isinstance(parsed, dict):
        return None
    if "memory_id" not in parsed or "dataset_name" not in parsed:
        return None
    return parsed


def _memory_record_text(value: str) -> str:
    record = _parse_memory_record(value)
    if record is None:
        return value
    summary = str(record.get("summary") or "").strip()
    source_label = str(record.get("source_label") or "").strip()
    if source_label and summary:
        return f"{source_label}: {summary}"
    if summary:
        return summary
    content = record.get("content")
    if isinstance(content, str) and content.strip():
        return content
    if isinstance(content, dict):
        return json.dumps(content, indent=2, sort_keys=True)
    return value


def format_recall_results(results: list[Any]) -> str | None:
    parts: list[str] = []
    for item in results:
        text = _extract_recall_text(item)
        if text:
            parts.append(text.strip())
    if not parts:
        return None
    return "\n\n---\n\n".join(parts)


def _result_references_case_id(text: str, case_id: str) -> bool:
    record = _parse_memory_record(text)
    if record is not None and str(record.get("case_id") or "").strip() == case_id:
        return True
    normalized = text.strip()
    if not normalized:
        return False
    markers = (
        f'"case_id": "{case_id}"',
        f'"case_id":"{case_id}"',
        f"case_id={case_id}",
        f"reference for case {case_id}",
        f'"forecast_run_id": "{case_id}"',
        f'"forecast_run_id":"{case_id}"',
        f"forecast_run_id={case_id}",
    )
    return any(marker in normalized for marker in markers)


def filter_results_excluding_case(results: list[Any], exclude_case_id: str) -> list[Any]:
    filtered: list[Any] = []
    for item in results:
        text = _extract_raw_text(item)
        if text is None or _result_references_case_id(text, exclude_case_id):
            continue
        record = _parse_memory_record(text)
        if record is not None:
            memory_id = str(record.get("memory_id") or "").strip()
            entry = get_memory_entry(memory_id) if memory_id else None
            if entry is not None and entry.get("status") == "forgotten":
                continue
        filtered.append(item)
    return filtered


async def _recall_async(
    *,
    query: str,
    top_k: int,
    dataset_name: str,
) -> list[Any]:
    import cognee

    return await cognee.recall(
        query_text=query,
        top_k=top_k,
        only_context=True,
        datasets=[dataset_name],
    )


async def _remember_async(*, data: str, dataset_name: str) -> None:
    import cognee

    await cognee.remember(data, dataset_name=dataset_name)


def recall_prior(
    *,
    dataset_name: str,
    query: str,
    case_id: str,
    top_k: int | None = None,
) -> str | None:
    if not enabled():
        return None
    ensure_storage_paths()
    resolved_top_k = recall_top_k() if top_k is None else top_k
    fetch_top_k = resolved_top_k + 3
    try:
        results = _recall_with_bootstrap(
            query=query,
            fetch_top_k=fetch_top_k,
            dataset_name=dataset_name,
            case_id=case_id,
        )
        results = filter_results_excluding_case(results, case_id)[:resolved_top_k]
        return truncate_memory_context(format_recall_results(results))
    except Exception as exc:
        if _is_missing_dataset_error(exc):
            return None
        raise RuntimeError(f"Cognee recall failed for case {case_id}: {exc}") from exc


def remember_text(*, dataset_name: str, case_id: str, text: str) -> None:
    if not enabled():
        return
    ensure_storage_paths()
    try:
        _run_async(_remember_async(data=text, dataset_name=dataset_name))
    except Exception as exc:
        raise RuntimeError(f"Cognee remember failed for case {case_id}: {exc}") from exc
