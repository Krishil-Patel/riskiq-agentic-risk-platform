from pydantic import Field

from risk_intelligence_ai.contexts.customer_communication.domain.models import (
    ApprovedTemplate,
    BusinessReviewStatus,
    CommunicationChannel,
    CustomerCommOutput,
    MessageDraft,
    SanitizedCaseSummary,
)
from risk_intelligence_ai.shared.kernel.diagnostics import AgentDiagnostics


class CustomerCommState(AgentDiagnostics):
    case_id: str
    thread_id: str | None = None

    template_id: str | None = None
    channel: CommunicationChannel = "email"
    language: str = "en"

    case_summary: SanitizedCaseSummary | None = None
    approved_template: ApprovedTemplate | None = None
    comms_policy: str | None = None

    draft_body: str | None = None
    subject: str | None = None
    placeholders_filled: dict[str, str] = Field(default_factory=dict)
    message_draft: MessageDraft | None = None

    output: CustomerCommOutput | None = None
    review_status: BusinessReviewStatus | None = None
    approver_id: str | None = None
    human_feedback: str | None = None
    memory_context: str | None = None
