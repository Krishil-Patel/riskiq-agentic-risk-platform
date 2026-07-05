from __future__ import annotations

import logging
import os
import queue
import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeVar

from risk_intelligence_ai.shared.kernel.diagnostics import append_warning
from risk_intelligence_ai.shared.observability.audit_logger import AuditLogger

logger = logging.getLogger(__name__)

StateT = TypeVar("StateT")

_worker_lock = threading.Lock()
_worker_thread: threading.Thread | None = None
_job_queue: queue.Queue[tuple[Callable[[], None], str] | None] = queue.Queue()


@dataclass(frozen=True)
class RememberJob:
    case_id: str
    run_id: str
    remember_fn: Callable[[], None]
    audit_event: str
    actor_type: str
    warning_prefix: str


def async_remember_enabled() -> bool:
    return os.environ.get("COGNEE_ASYNC_REMEMBER", "true").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _ensure_worker() -> None:
    global _worker_thread
    with _worker_lock:
        if _worker_thread is not None and _worker_thread.is_alive():
            return
        _worker_thread = threading.Thread(
            target=_remember_worker,
            name="cognee-remember-worker",
            daemon=True,
        )
        _worker_thread.start()


def _remember_worker() -> None:
    while True:
        item = _job_queue.get()
        try:
            if item is None:
                return
            job_fn, label = item
            try:
                job_fn()
            except Exception:
                logger.exception("Background Cognee remember failed (%s)", label)
        finally:
            _job_queue.task_done()


def _run_remember_job(
    *,
    case_id: str,
    run_id: str,
    remember_fn: Callable[[], None],
    audit_event: str,
    actor_type: str,
    get_audit_logger: Callable[[], AuditLogger],
) -> None:
    try:
        remember_fn()
        get_audit_logger().log(
            case_id,
            audit_event,
            actor_type=actor_type,
            payload={"run_id": run_id, "status": "ok"},
        )
    except Exception as exc:
        get_audit_logger().log(
            case_id,
            audit_event,
            actor_type=actor_type,
            payload={"run_id": run_id, "status": "error", "error": str(exc)},
        )
        raise


def schedule_remember_jobs(
    jobs: list[RememberJob],
    *,
    get_audit_logger: Callable[[], AuditLogger],
    flush_case_id: str | None = None,
) -> None:
    if not jobs:
        return

    def run_batch() -> None:
        for job in jobs:
            _run_remember_job(
                case_id=job.case_id,
                run_id=job.run_id,
                remember_fn=job.remember_fn,
                audit_event=job.audit_event,
                actor_type=job.actor_type,
                get_audit_logger=get_audit_logger,
            )
        if flush_case_id is not None:
            get_audit_logger().flush(flush_case_id)

    if async_remember_enabled():
        _ensure_worker()
        _job_queue.put((run_batch, jobs[0].audit_event))
        return

    try:
        run_batch()
    except Exception as exc:
        logger.warning("Synchronous Cognee remember batch failed: %s", exc)


def remember_with_audit(
    state: StateT,
    *,
    case_id: str,
    run_id: str,
    remember_fn: Callable[[], None],
    audit_event: str,
    actor_type: str,
    warning_prefix: str,
    get_audit_logger: Callable[[], AuditLogger],
    flush_case_id: str | None = None,
) -> StateT:
    job = RememberJob(
        case_id=case_id,
        run_id=run_id,
        remember_fn=remember_fn,
        audit_event=audit_event,
        actor_type=actor_type,
        warning_prefix=warning_prefix,
    )

    if async_remember_enabled():
        schedule_remember_jobs(
            [job],
            get_audit_logger=get_audit_logger,
            flush_case_id=flush_case_id,
        )
        return state

    try:
        _run_remember_job(
            case_id=case_id,
            run_id=run_id,
            remember_fn=remember_fn,
            audit_event=audit_event,
            actor_type=actor_type,
            get_audit_logger=get_audit_logger,
        )
        if flush_case_id is not None:
            get_audit_logger().flush(flush_case_id)
        return state
    except Exception as exc:
        if flush_case_id is not None:
            get_audit_logger().flush(flush_case_id)
        return state.model_copy(
            update={
                "warnings": append_warning(state.warnings, f"{warning_prefix}: {exc}"),
            }
        )
