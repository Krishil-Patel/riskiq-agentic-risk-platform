from __future__ import annotations


def customer_greeting_name(
    *,
    first_name: str | None,
    last_name: str | None = None,
) -> str | None:
    first = (first_name or "").strip()
    last = (last_name or "").strip()
    if first:
        return first
    if last:
        return last
    return None


def customer_full_name(
    *,
    first_name: str | None,
    last_name: str | None = None,
) -> str | None:
    parts = [part for part in ((first_name or "").strip(), (last_name or "").strip()) if part]
    return " ".join(parts) if parts else None
