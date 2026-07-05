from risk_intelligence_ai.contexts.customer_communication.domain.models import CustomerCommOutput, MessageDraft
from risk_intelligence_ai.contexts.customer_communication.graph.nodes._helpers import (
    build_fallback_placeholders,
    render_template,
)
from risk_intelligence_ai.contexts.customer_communication.graph.state import CustomerCommState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def assemble_output(state: CustomerCommState) -> CustomerCommState:
    if blocking_error(state) and state.case_summary is None:
        return state

    if state.case_summary is None or state.approved_template is None:
        return state.model_copy(update={"data_error": "Missing case summary or approved template"})

    template = state.approved_template
    placeholders = state.placeholders_filled
    if state.use_fallback or not placeholders:
        placeholders = build_fallback_placeholders(state.case_summary, template)

    draft_body = render_template(template.body_template, placeholders)
    subject = (
        render_template(template.subject_template, placeholders)
        if template.subject_template
        else None
    )

    output = CustomerCommOutput(
        template_id=template.template_id,
        draft_body=draft_body,
        channel=state.channel,
        language=state.language,
        placeholders_filled=placeholders,
        subject=subject,
    )

    return state.model_copy(
        update={
            "placeholders_filled": placeholders,
            "draft_body": draft_body,
            "subject": subject,
            "message_draft": state.message_draft or MessageDraft(placeholders_filled=placeholders),
            "output": output,
        }
    )
