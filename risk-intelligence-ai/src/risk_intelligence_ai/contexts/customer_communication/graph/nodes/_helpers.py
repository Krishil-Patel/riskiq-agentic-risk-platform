from __future__ import annotations

import re

from risk_intelligence_ai.contexts.customer_communication.domain.models import (
    ApprovedTemplate,
    SanitizedCaseSummary,
)
from risk_intelligence_ai.contexts.customer_communication.tools._helpers import contains_internal_terms

_PLACEHOLDER_PATTERN = re.compile(r"\{\{([a-zA-Z0-9_]+)\}\}")
_PLACEHOLDER_LIKE_VALUE = re.compile(r"^\[.+\]$|^\{\{.*\}\}$")


def _is_placeholder_like_value(value: str) -> bool:
    stripped = value.strip()
    return not stripped or bool(_PLACEHOLDER_LIKE_VALUE.match(stripped))


def required_placeholders(template: ApprovedTemplate) -> frozenset[str]:
    placeholders: set[str] = set()
    for source in (template.body_template, template.subject_template):
        if not source:
            continue
        placeholders.update(_PLACEHOLDER_PATTERN.findall(source))
    if template.allowed_placeholders:
        return frozenset(placeholders & set(template.allowed_placeholders))
    return frozenset(placeholders)


def render_template(template_text: str, placeholders_filled: dict[str, str]) -> str:
    rendered = template_text
    for name, value in placeholders_filled.items():
        rendered = rendered.replace(f"{{{{{name}}}}}", value)
    return rendered.strip()


def build_fallback_placeholders(
    case_summary: SanitizedCaseSummary,
    template: ApprovedTemplate,
) -> dict[str, str]:
    values = {
        "customer_name": case_summary.customer_greeting_name or "Customer",
        "activity_summary": case_summary.activity_summary,
        "requested_action": case_summary.requested_action or "",
        "contact_reason": case_summary.contact_reason,
    }
    required = required_placeholders(template)
    return {name: values[name] for name in required if name in values}


def normalize_placeholders_filled(
    raw: dict[str, str],
    *,
    template: ApprovedTemplate,
    case_summary: SanitizedCaseSummary,
) -> tuple[dict[str, str], list[str]]:
    warnings: list[str] = []
    allowed = set(template.allowed_placeholders)
    fallback = build_fallback_placeholders(case_summary, template)
    required = required_placeholders(template)

    dropped = sorted(set(raw) - allowed)
    if dropped:
        warnings.append(f"Dropped unknown placeholders from LLM output: {dropped}")

    normalized: dict[str, str] = {}
    for key in sorted(required):
        candidate = raw.get(key, "").strip() if key in raw else ""
        if _is_placeholder_like_value(candidate):
            normalized[key] = fallback[key]
            if candidate:
                warnings.append(f"Replaced placeholder-like value for {key!r}")
        else:
            normalized[key] = candidate

    return normalized, warnings


def validate_placeholders(
    template: ApprovedTemplate,
    placeholders_filled: dict[str, str],
) -> list[str]:
    errors: list[str] = []
    allowed = set(template.allowed_placeholders)
    required = required_placeholders(template)

    unknown = sorted(set(placeholders_filled) - allowed)
    if unknown:
        errors.append(f"Unknown placeholders: {unknown}")

    missing = sorted(required - set(placeholders_filled))
    if missing:
        errors.append(f"Missing placeholders: {missing}")

    empty = sorted(name for name, value in placeholders_filled.items() if not value.strip())
    if empty:
        errors.append(f"Empty placeholders: {empty}")

    return errors


def validate_rendered_message(
    *,
    template: ApprovedTemplate,
    placeholders_filled: dict[str, str],
    draft_body: str,
    subject: str | None,
) -> list[str]:
    errors = validate_placeholders(template, placeholders_filled)
    expected_body = render_template(template.body_template, placeholders_filled)
    if draft_body.strip() != expected_body:
        errors.append("Draft body does not match approved template render")

    if template.subject_template:
        expected_subject = render_template(template.subject_template, placeholders_filled)
        if (subject or "").strip() != expected_subject:
            errors.append("Subject does not match approved template render")

    internal_terms = contains_internal_terms(draft_body)
    if internal_terms:
        errors.append(f"Internal terms present: {internal_terms}")

    if subject:
        subject_terms = contains_internal_terms(subject)
        if subject_terms:
            errors.append(f"Internal terms in subject: {subject_terms}")

    return errors
