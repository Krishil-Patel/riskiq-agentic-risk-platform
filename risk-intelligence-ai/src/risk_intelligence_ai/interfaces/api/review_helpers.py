from __future__ import annotations

import threading
from typing import TypeVar

from fastapi import HTTPException
from langgraph.types import Command
from pydantic import BaseModel

StateT = TypeVar("StateT", bound=BaseModel)

_review_locks: dict[str, threading.Lock] = {}
_review_locks_guard = threading.Lock()


def _lock_for_thread(thread_id: str) -> threading.Lock:
    with _review_locks_guard:
        lock = _review_locks.get(thread_id)
        if lock is None:
            lock = threading.Lock()
            _review_locks[thread_id] = lock
        return lock


def resume_graph_review(
    graph,
    *,
    thread_id: str,
    decision: str,
    feedback: str | None,
    state_cls: type[StateT],
) -> tuple[StateT, bool]:
    """Resume a HITL graph once. Returns (state, already_completed).

    If another review is in progress for the same thread, raises HTTP 409.
    If the graph already finished (no pending interrupt), returns cached state.
    """
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = graph.get_state(config)
    if not snapshot.values:
        raise HTTPException(status_code=404, detail="Thread not found")

    if not snapshot.next:
        return state_cls.model_validate(snapshot.values), True

    lock = _lock_for_thread(thread_id)
    if not lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="Review already in progress for this thread")

    try:
        snapshot = graph.get_state(config)
        if not snapshot.next:
            return state_cls.model_validate(snapshot.values), True

        result = graph.invoke(
            Command(resume={"decision": decision, "feedback": feedback}),
            config,
        )
        return state_cls.model_validate(result), False
    finally:
        lock.release()
