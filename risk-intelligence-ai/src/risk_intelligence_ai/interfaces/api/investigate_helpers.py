from __future__ import annotations

import json

from risk_intelligence_ai.app.bootstrap import get_container
from risk_intelligence_ai.interfaces.api.schemas import ContextSource, InvestigateResponse
from risk_intelligence_ai.platform.cognee.influence import build_memory_influence_summary

PRIOR_COMM_MARKER = "Recalled communication guidance:"


def extract_memory_context(state: object) -> str | None:
    memory_context = getattr(state, "memory_context", None)
    if isinstance(memory_context, str) and memory_context.strip():
        return memory_context.strip()

    comms_policy = getattr(state, "comms_policy", None)
    if isinstance(comms_policy, str) and PRIOR_COMM_MARKER in comms_policy:
        recalled = comms_policy.split(PRIOR_COMM_MARKER, 1)[1].strip()
        return recalled or None

    return None


def _audit_lookup_id(state: object) -> str | None:
    for attr in ("case_id", "forecast_run_id", "report_id", "execution_id", "feature_set", "model_version"):
        value = getattr(state, attr, None)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def fetch_memory_events(state: object, *, limit: int = 10) -> list[dict]:
    lookup_id = _audit_lookup_id(state)
    if lookup_id is None:
        return []
    return get_container().audit_repository.list_memory_events(case_id=lookup_id, limit=limit)


def _extract_memory_influence_note(state: object) -> str | None:
    output = getattr(state, "output", None)
    if output is not None:
        note = getattr(output, "memory_influence_note", None)
        if isinstance(note, str) and note.strip():
            return note.strip()

    note = getattr(state, "memory_influence_note", None)
    if isinstance(note, str) and note.strip():
        return note.strip()

    return None


def _format_context_payload(value: object) -> str | None:
    if isinstance(value, str):
        stripped = value.strip()
        return stripped or None
    if isinstance(value, dict) and value:
        return json.dumps(value, indent=2, sort_keys=True)
    return None


def extract_context_sources(state: object) -> list[ContextSource]:
    sources: list[ContextSource] = []

    authoritative_fields: dict[str, str] = {}
    for key, value in (
        ("case_id", getattr(state, "case_id", None)),
        ("execution_id", getattr(state, "execution_id", None)),
        ("feature_set", getattr(state, "feature_set", None)),
        ("model_version", getattr(state, "model_version", None)),
        ("forecast_run_id", getattr(state, "forecast_run_id", None)),
        ("report_id", getattr(state, "report_id", None)),
    ):
        if isinstance(value, str) and value.strip():
            authoritative_fields[key] = value.strip()
    if authoritative_fields:
        sources.append(
            ContextSource(
                label="Authoritative data",
                memory_type="authoritative",
                context=json.dumps(authoritative_fields, indent=2, sort_keys=True),
            )
        )

    memory_context = extract_memory_context(state)
    if memory_context:
        sources.append(
            ContextSource(
                label="Prior approved memory",
                memory_type="episodic",
                context=memory_context,
            )
        )

    upstream_context = _format_context_payload(getattr(state, "current_forecast_explanation", None))
    if upstream_context:
        sources.append(
            ContextSource(
                label="Current upstream explanation",
                memory_type="upstream_context",
                context=upstream_context,
            )
        )

    reference_guidance = _format_context_payload(getattr(state, "reference_guidance", None))
    if reference_guidance is None:
        reference_guidance = _format_context_payload(getattr(state, "standards_context", None))

    comms_policy = getattr(state, "comms_policy", None)
    if reference_guidance is None and isinstance(comms_policy, str):
        reference_guidance = comms_policy.split(PRIOR_COMM_MARKER, 1)[0].strip() or None

    if reference_guidance:
        sources.append(
            ContextSource(
                label="Reference guidance",
                memory_type="reference",
                context=reference_guidance,
            )
        )

    return sources


def build_investigate_response(
    state: object,
    *,
    thread_id: str,
    interrupted: bool,
    review_status: str | None = None,
    error: str | None = None,
) -> InvestigateResponse:
    output = getattr(state, "output", None)
    output_payload = output.model_dump() if output is not None and hasattr(output, "model_dump") else None
    memory_context = extract_memory_context(state)
    influence_note = _extract_memory_influence_note(state)

    return InvestigateResponse(
        thread_id=thread_id,
        interrupted=interrupted,
        review_status=review_status,
        output=output_payload,
        error=error,
        memory_context=memory_context,
        memory_influence_summary=build_memory_influence_summary(
            memory_context=memory_context,
            influence_note=influence_note,
        ),
        memory_events=fetch_memory_events(state),
        context_sources=extract_context_sources(state),
    )
