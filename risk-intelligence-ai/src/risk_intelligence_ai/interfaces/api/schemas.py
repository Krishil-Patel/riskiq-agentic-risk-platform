from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ContextSource(BaseModel):
    label: str
    memory_type: Literal["authoritative", "episodic", "reference", "upstream_context"]
    context: str | None = None


class InvestigateResponse(BaseModel):
    thread_id: str
    interrupted: bool
    review_status: str | None = None
    output: dict | None = None
    error: str | None = None
    memory_context: str | None = None
    memory_influence_summary: str | None = None
    memory_events: list[dict] = Field(default_factory=list)
    context_sources: list[ContextSource] = Field(default_factory=list)
