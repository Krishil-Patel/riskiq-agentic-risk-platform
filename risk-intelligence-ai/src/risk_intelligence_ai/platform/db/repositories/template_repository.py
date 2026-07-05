from __future__ import annotations

from risk_intelligence_ai.contexts.customer_communication.domain.models import (
    ApprovedTemplate,
    CommunicationChannel,
    SanitizedCaseSummary,
)

_DEFAULT_TEMPLATES: dict[str, ApprovedTemplate] = {
    "verify-activity-v1": ApprovedTemplate(
        template_id="verify-activity-v1",
        channel="email",
        language="en",
        version="1.0",
        subject_template="Important notice about your account",
        body_template=(
            "Hello {{customer_name}},\n\n"
            "{{activity_summary}}\n\n"
            "{{requested_action}}\n\n"
            "If you did not authorize this activity, please contact us immediately.\n\n"
            "Thank you,\n"
            "Customer Support"
        ),
        allowed_placeholders=frozenset({
            "customer_name",
            "activity_summary",
            "requested_action",
        }),
    ),
    "verify-activity-sms-v1": ApprovedTemplate(
        template_id="verify-activity-sms-v1",
        channel="sms",
        language="en",
        version="1.0",
        body_template=(
            "Hi {{customer_name}}. {{activity_summary}} {{requested_action}} "
            "Reply if unauthorized."
        ),
        allowed_placeholders=frozenset({
            "customer_name",
            "activity_summary",
            "requested_action",
        }),
    ),
    "payment_delay_notice": ApprovedTemplate(
        template_id="payment_delay_notice",
        channel="email",
        language="en",
        version="1.0",
        subject_template="Update on your recent payment",
        body_template=(
            "Dear {{customer_name}},\n\n"
            "We are writing regarding case {{case_id}}. A scheduled payment has "
            "experienced a processing delay. Our team is reviewing the transaction "
            "and will provide an update within 2 business days.\n\n"
            "If you have questions, please contact us at {{support_phone}}.\n\n"
            "Thank you for your patience."
        ),
        allowed_placeholders=frozenset({
            "customer_name",
            "case_id",
            "support_phone",
            "activity_summary",
            "requested_action",
        }),
    ),
    "account_activity_alert": ApprovedTemplate(
        template_id="account_activity_alert",
        channel="email",
        language="en",
        version="1.0",
        subject_template="Regarding recent account activity",
        body_template=(
            "Dear {{customer_name}},\n\n"
            "{{activity_summary}}\n\n"
            "{{requested_action}}\n\n"
            "If you did not authorize this activity, please contact us immediately."
        ),
        allowed_placeholders=frozenset({
            "customer_name",
            "activity_summary",
            "requested_action",
            "case_id",
        }),
    ),
    "fraud_verification": ApprovedTemplate(
        template_id="fraud_verification",
        channel="email",
        language="en",
        version="1.0",
        subject_template="Please verify recent account activity",
        body_template=(
            "Dear {{customer_name}},\n\n"
            "{{activity_summary}}\n\n"
            "{{requested_action}}\n\n"
            "If you did not authorize this activity, please contact us immediately."
        ),
        allowed_placeholders=frozenset({
            "customer_name",
            "activity_summary",
            "requested_action",
            "case_id",
        }),
    ),
    "case_resolution": ApprovedTemplate(
        template_id="case_resolution",
        channel="email",
        language="en",
        version="1.0",
        subject_template="Your case has been resolved",
        body_template=(
            "Dear {{customer_name}},\n\n"
            "Your case {{case_id}} has been reviewed and resolved. "
            "{{requested_action}}\n\n"
            "Thank you for banking with us."
        ),
        allowed_placeholders=frozenset({
            "customer_name",
            "case_id",
            "requested_action",
            "activity_summary",
        }),
    ),
}

_DEFAULT_TEMPLATE_BY_CHANNEL_LANGUAGE: dict[tuple[CommunicationChannel, str], str] = {
    ("email", "en"): "verify-activity-v1",
    ("sms", "en"): "verify-activity-sms-v1",
}


def infer_template_id(
    *,
    channel: CommunicationChannel,
    language: str,
    case_summary: SanitizedCaseSummary | None = None,
) -> str:
    """Choose an approved template from adjudicated workflow context (agentic selection)."""
    if case_summary is not None:
        outcome = case_summary.adjudicated_outcome
        reason = case_summary.contact_reason.lower()
        feedback = (case_summary.requested_action or "").lower()

        if channel == "sms":
            return "verify-activity-sms-v1"

        if outcome == "verification_requested" or "verify" in feedback:
            return "fraud_verification"
        if outcome in {"confirmed_by_customer", "activity_explained", "no_action_required"}:
            return "case_resolution"
        if "delay" in reason or "delay" in feedback or "payment" in reason:
            return "payment_delay_notice"
        if outcome == "under_review" or "activity" in reason:
            return "account_activity_alert"

    default_id = _DEFAULT_TEMPLATE_BY_CHANNEL_LANGUAGE.get((channel, language.strip().lower()))
    return default_id or "verify-activity-v1"


class TemplateRepository:
    def list_templates(
        self,
        *,
        channel: CommunicationChannel | None = None,
        language: str | None = None,
    ) -> list[ApprovedTemplate]:
        templates = list(_DEFAULT_TEMPLATES.values())
        if channel is not None:
            templates = [item for item in templates if item.channel == channel]
        if language is not None:
            normalized = language.strip().lower()
            templates = [item for item in templates if item.language.lower() == normalized]
        return templates

    def get_template(
        self,
        template_id: str,
        *,
        channel: CommunicationChannel | None = None,
        language: str | None = None,
    ) -> ApprovedTemplate:
        template = _DEFAULT_TEMPLATES.get(template_id)
        if template is None:
            raise ValueError(f"Approved template not found: {template_id}")
        if channel is not None and template.channel != channel:
            raise ValueError(
                f"Template {template_id!r} is for channel {template.channel!r}, not {channel!r}"
            )
        if language is not None and template.language.lower() != language.strip().lower():
            raise ValueError(
                f"Template {template_id!r} is for language {template.language!r}, not {language!r}"
            )
        return template

    def resolve_template(
        self,
        *,
        channel: CommunicationChannel,
        language: str,
        template_id: str | None = None,
        case_summary: SanitizedCaseSummary | None = None,
    ) -> ApprovedTemplate:
        resolved_id = template_id
        if not resolved_id:
            resolved_id = infer_template_id(
                channel=channel,
                language=language,
                case_summary=case_summary,
            )
        return self.get_template(resolved_id, channel=channel, language=language)
