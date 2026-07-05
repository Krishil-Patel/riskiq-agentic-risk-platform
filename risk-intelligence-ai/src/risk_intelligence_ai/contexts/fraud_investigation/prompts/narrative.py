from __future__ import annotations

import json

from langchain_core.messages import HumanMessage

from risk_intelligence_ai.contexts.fraud_investigation.prompts.evidence_context import (
    CONTRIBUTING_FACTOR_EXAMPLE,
    citation_ids,
    shape_evidence_for_prompt,
)


def build_narrative_messages(
    *,
    case_id: str,
    risk_tier: str | None,
    customer_first_name: str | None = None,
    masked_evidence: list[dict],
    validation_errors: list[str] | None = None,
    memory_context: str | None = None,
    retry_count: int = 0,
) -> list[HumanMessage]:
    shaped = shape_evidence_for_prompt(masked_evidence)
    ids = citation_ids(shaped)

    sections = [
        f"Case ID: {case_id}",
        "Entity ID: [MASKED]",
        f"Risk tier: {risk_tier}",
    ]
    if customer_first_name:
        sections.append(f"Customer first name: {customer_first_name}")
    sections.extend([
        f"Valid citation ids (use exactly): {', '.join(ids) if ids else 'none'}",
        f"""Contributing factor example (citation must match a valid id above):
{CONTRIBUTING_FACTOR_EXAMPLE}""",
        f"""Evidence (ordered by importance):
{json.dumps(shaped, indent=2, default=str)}""",
    ])

    if memory_context:
        sections.append(
            f"""Prior investigation context (non-citable — do NOT use as evidence citations):
{memory_context.strip()}"""
        )

    if retry_count > 0:
        sections.append(
            f"Retry attempt: {retry_count}. Fix the issues below in this draft."
        )

    if validation_errors:
        recent = validation_errors[-5:]
        sections.append(
            f"""Previous attempt validation errors:
{"\n".join(f"- {err}" for err in recent)}"""
        )

    return [HumanMessage(content="\n\n".join(sections))]
