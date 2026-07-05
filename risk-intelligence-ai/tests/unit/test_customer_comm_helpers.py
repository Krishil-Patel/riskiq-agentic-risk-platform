from risk_intelligence_ai.contexts.customer_communication.domain.models import ApprovedTemplate, SanitizedCaseSummary
from risk_intelligence_ai.contexts.customer_communication.graph.nodes._helpers import (
    normalize_placeholders_filled,
)


def test_normalize_placeholders_drops_unknown_schema_keys() -> None:
    template = ApprovedTemplate(
        template_id="verify-activity-v1",
        channel="email",
        language="en",
        version="1.0",
        body_template="Hello {{customer_name}}, {{activity_summary}} {{requested_action}}",
        allowed_placeholders=frozenset({
            "customer_name",
            "activity_summary",
            "requested_action",
        }),
    )
    summary = SanitizedCaseSummary(
        case_id="case_001",
        customer_greeting_name="Jordan",
        activity_summary="We noticed recent payment activity on your account.",
        adjudicated_outcome="verification_requested",
        contact_reason="Post-adjudication customer contact is required.",
        requested_action="Please confirm whether you authorized this activity.",
    )

    normalized, warnings = normalize_placeholders_filled(
        {
            "title": "ignored",
            "type": "ignored",
            "customer_name": "[Customer Name]",
        },
        template=template,
        case_summary=summary,
    )

    assert normalized == {
        "activity_summary": summary.activity_summary,
        "customer_name": "Jordan",
        "requested_action": summary.requested_action,
    }
    assert any("Dropped unknown placeholders" in warning for warning in warnings)
    assert any("placeholder-like value" in warning for warning in warnings)
