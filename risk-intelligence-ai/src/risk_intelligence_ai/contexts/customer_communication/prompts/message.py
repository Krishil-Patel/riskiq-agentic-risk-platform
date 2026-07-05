from __future__ import annotations

import json

from langchain_core.messages import HumanMessage


def build_message_messages(
    *,
    case_id: str,
    channel: str,
    language: str,
    body_template: str,
    subject_template: str | None,
    allowed_placeholders: frozenset[str],
    case_summary: dict,
    comms_policy: str,
    validation_errors: list[str] | None = None,
    retry_count: int = 0,
) -> list[HumanMessage]:
    sections = [
        f"Case ID: {case_id}",
        f"Channel: {channel}",
        f"Language: {language}",
        f"Allowed placeholders (fill only these): {', '.join(sorted(allowed_placeholders))}",
        f"""Approved body template (do not rewrite — fill placeholders only):
{body_template}""",
    ]

    if subject_template:
        sections.append(
            f"""Approved subject template (do not rewrite — fill placeholders only):
{subject_template}"""
        )

    sections.append(
        f"""Sanitized case summary:
{json.dumps(case_summary, indent=2, default=str)}"""
    )
    sections.append(
        f"""Communication policy:
{comms_policy.strip()}"""
    )

    if retry_count > 0:
        sections.append(f"Retry attempt: {retry_count}. Fix the issues below in this draft.")

    if validation_errors:
        recent = validation_errors[-5:]
        sections.append(
            "Previous attempt validation errors:\n"
            + "\n".join(f"- {err}" for err in recent)
        )

    sections.append(
        """Return JSON with placeholders_filled only. Example:
{
  "placeholders_filled": {
    "customer_name": "Alex",
    "activity_summary": "We noticed recent payment activity on your account.",
    "requested_action": "Please confirm whether you authorized this activity."
  }
}
Use only the allowed placeholder names shown above. Do not include draft_body, subject, title, or type."""
    )

    return [HumanMessage(content="\n\n".join(sections))]
