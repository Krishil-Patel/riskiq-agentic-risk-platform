from __future__ import annotations

from datetime import datetime

from risk_intelligence_ai.contexts.customer_communication.domain.models import (
    AdjudicatedOutcomeLabel,
    SanitizedTransactionSummary,
)

_INTERNAL_TERMS = frozenset({
    "shap",
    "risk score",
    "fraud score",
    "anomaly score",
    "rule hit",
    "threshold",
    "model",
    "peer segment",
    "baseline",
})


def format_amount(amount: float) -> str:
    return f"${amount:,.2f}"


def format_transaction_date(txn_ts: str) -> str:
    parsed = datetime.fromisoformat(txn_ts.replace("Z", "+00:00"))
    return parsed.date().isoformat()


def channel_display(channel: str) -> str:
    return channel.replace("_", " ")


def build_transaction_summaries(transactions: list[dict]) -> list[SanitizedTransactionSummary]:
    summaries: list[SanitizedTransactionSummary] = []
    for txn in transactions:
        amount = float(txn["amount"])
        summaries.append(
            SanitizedTransactionSummary(
                date=format_transaction_date(str(txn["ts"])),
                amount_display=format_amount(amount),
                merchant_display=None,
                description=f"Payment via {channel_display(str(txn['channel']))}",
            )
        )
    return summaries


def build_activity_summary(transactions: list[dict]) -> str:
    if not transactions:
        return "We noticed activity on your account that we would like to discuss with you."

    if len(transactions) == 1:
        txn = transactions[0]
        return (
            f"We noticed a recent payment of {format_amount(float(txn['amount']))} "
            f"on {format_transaction_date(str(txn['ts']))}."
        )

    highest = max(transactions, key=lambda item: float(item["amount"]))
    return (
        f"We noticed {len(transactions)} recent payments on your account, "
        f"including a payment of {format_amount(float(highest['amount']))} "
        f"on {format_transaction_date(str(highest['ts']))}."
    )


def default_requested_action() -> str:
    return "Please confirm whether you authorized this activity."


def map_adjudication_outcome(outcome: str | None) -> AdjudicatedOutcomeLabel:
    normalized = (outcome or "").strip().lower()
    if normalized == "approve":
        return "verification_requested"
    if normalized == "inconclusive":
        return "under_review"
    if normalized == "reject":
        return "no_action_required"
    return "under_review"


def default_contact_reason() -> str:
    return "Post-adjudication customer contact is required."


def contains_internal_terms(text: str) -> list[str]:
    lowered = text.lower()
    return [term for term in _INTERNAL_TERMS if term in lowered]
