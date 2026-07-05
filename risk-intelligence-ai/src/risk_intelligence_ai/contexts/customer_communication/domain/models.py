from typing import Literal

from pydantic import BaseModel, Field, field_validator

CommunicationChannel = Literal["email", "sms", "push", "letter"]

BusinessReviewStatus = Literal[
    "pending_business_review",
    "approved",
    "rejected",
    "revise",
]

AdjudicatedOutcomeLabel = Literal[
    "under_review",
    "confirmed_by_customer",
    "verification_requested",
    "activity_explained",
    "no_action_required",
]

DEFAULT_LIMITATIONS = (
    "Draft only - not sent to the customer.",
    "Requires business approval before dispatch.",
)


class SanitizedTransactionSummary(BaseModel):
    """Customer-visible transaction detail with internal identifiers removed."""

    date: str
    amount_display: str
    merchant_display: str | None = None
    description: str | None = None


class SanitizedCaseSummary(BaseModel):
    """Adjudicated case context safe for customer-facing communication."""

    case_id: str
    customer_greeting_name: str | None = None
    customer_email: str | None = None
    activity_summary: str
    adjudicated_outcome: AdjudicatedOutcomeLabel
    contact_reason: str
    requested_action: str | None = None
    transaction_summaries: list[SanitizedTransactionSummary] = Field(default_factory=list)

    @field_validator(
        "activity_summary",
        "contact_reason",
        "requested_action",
        mode="before",
    )
    @classmethod
    def strip_optional_text(cls, v: object) -> str | None:
        if v is None:
            return None
        if not isinstance(v, str):
            raise TypeError("must be a string")
        stripped = v.strip()
        if not stripped:
            raise ValueError("must not be empty")
        return stripped

    @field_validator("customer_greeting_name", mode="before")
    @classmethod
    def strip_greeting_name(cls, v: object) -> str | None:
        if v is None:
            return None
        if not isinstance(v, str):
            raise TypeError("customer_greeting_name must be a string")
        stripped = v.strip()
        return stripped or None

    @field_validator("customer_email", mode="before")
    @classmethod
    def strip_customer_email(cls, v: object) -> str | None:
        if v is None:
            return None
        if not isinstance(v, str):
            raise TypeError("customer_email must be a string")
        stripped = v.strip()
        return stripped or None


class ApprovedTemplate(BaseModel):
    template_id: str
    channel: CommunicationChannel
    language: str
    version: str
    subject_template: str | None = None
    body_template: str
    allowed_placeholders: frozenset[str] = Field(default_factory=frozenset)

    @field_validator("language", "version", "body_template", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        if not isinstance(v, str):
            raise TypeError("must be a string")
        stripped = v.strip()
        if not stripped:
            raise ValueError("must not be empty")
        return stripped

    @field_validator("allowed_placeholders", mode="before")
    @classmethod
    def normalize_allowed_placeholders(cls, v: object) -> frozenset[str]:
        if isinstance(v, frozenset):
            return v
        if isinstance(v, (set, list, tuple)):
            return frozenset(str(item).strip() for item in v if str(item).strip())
        raise TypeError("allowed_placeholders must be a set of placeholder names")


class MessageDraft(BaseModel):
    """Structured LLM output — placeholder values only, not free-form body text."""

    placeholders_filled: dict[str, str] = Field(default_factory=dict)

    @field_validator("placeholders_filled", mode="before")
    @classmethod
    def strip_placeholder_values(cls, v: object) -> dict[str, str]:
        if not isinstance(v, dict):
            raise TypeError("placeholders_filled must be a dict")
        cleaned: dict[str, str] = {}
        for key, value in v.items():
            name = str(key).strip()
            if not name:
                raise ValueError("placeholder names must not be empty")
            if not isinstance(value, str):
                raise TypeError(f"placeholder {name!r} must be a string")
            stripped = value.strip()
            if not stripped:
                raise ValueError(f"placeholder {name!r} must not be empty")
            cleaned[name] = stripped
        return cleaned


class CustomerCommOutput(BaseModel):
    template_id: str
    draft_body: str
    channel: CommunicationChannel
    language: str
    placeholders_filled: dict[str, str] = Field(default_factory=dict)
    subject: str | None = None
    non_authoritative: bool = True
    review_status: BusinessReviewStatus = "pending_business_review"
    limitations: list[str] = Field(default_factory=lambda: list(DEFAULT_LIMITATIONS))

    @field_validator("draft_body", "language", mode="before")
    @classmethod
    def strip_required_text(cls, v: object) -> str:
        if not isinstance(v, str):
            raise TypeError("must be a string")
        stripped = v.strip()
        if not stripped:
            raise ValueError("must not be empty")
        return stripped

    @field_validator("subject", mode="before")
    @classmethod
    def strip_subject(cls, v: object) -> str | None:
        if v is None:
            return None
        if not isinstance(v, str):
            raise TypeError("subject must be a string")
        stripped = v.strip()
        return stripped or None
