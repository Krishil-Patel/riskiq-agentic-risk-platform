from __future__ import annotations

import re

ADVISORY_PREFIX = "Memory (advisory):"

_CASE_REF = re.compile(r"case_\d+")
_FORECAST_REF = re.compile(r"forecast_run_[a-z0-9_]+")


def extract_prior_references(text: str | None) -> list[str]:
    if not text or not text.strip():
        return []
    refs: list[str] = []
    seen: set[str] = set()
    for pattern in (_CASE_REF, _FORECAST_REF):
        for match in pattern.findall(text):
            if match not in seen:
                seen.add(match)
                refs.append(match)
    return refs


def _normalize_influence_note(note: str) -> str:
    stripped = note.strip()
    if stripped.lower().startswith(ADVISORY_PREFIX.lower()):
        return stripped
    return f"{ADVISORY_PREFIX} {stripped}"


def build_memory_influence_summary(
    *,
    memory_context: str | None,
    influence_note: str | None = None,
) -> str | None:
    if influence_note and influence_note.strip():
        return _normalize_influence_note(influence_note)

    if not memory_context or not memory_context.strip():
        return None

    refs = extract_prior_references(memory_context)
    if refs:
        ref_text = ", ".join(refs[:3])
        suffix = f" and {len(refs) - 3} more" if len(refs) > 3 else ""
        return (
            f"{ADVISORY_PREFIX} Prior workflow context from {ref_text}{suffix} "
            "informed routing and escalation emphasis on this run."
        )

    return (
        f"{ADVISORY_PREFIX} Prior workflow memory informed routing and escalation "
        "emphasis on this run."
    )
