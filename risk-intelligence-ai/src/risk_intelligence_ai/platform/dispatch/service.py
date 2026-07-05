from __future__ import annotations

import json
import os
import re
import smtplib
import uuid
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Literal

DispatchChannel = Literal["email", "sms", "in_app", "callback_script", "push"]

# Carrier email-to-SMS gateways (free forever — uses your SMTP account, no SMS API credits).
CARRIER_SMS_GATEWAYS: dict[str, str] = {
    "att": "txt.att.net",
    "tmobile": "tmomail.net",
    "verizon": "vtext.com",
    "uscellular": "email.uscc.net",
    "sprint": "messaging.sprintpcs.com",
}


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _outbox_root() -> Path:
    return Path(os.environ.get("DISPATCH_OUTBOX_PATH", "data/outbox"))


def _write_outbox(channel: str, payload: dict) -> str:
    folder = _outbox_root() / channel
    folder.mkdir(parents=True, exist_ok=True)
    message_id = uuid.uuid4().hex
    path = folder / f"{message_id}.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return str(path)


def _smtp_configured() -> bool:
    return bool(os.environ.get("SMTP_HOST", "").strip())


def phone_to_sms_gateway_address(phone: str) -> str:
    """Map a US phone number to a carrier email-to-SMS gateway address."""
    digits = re.sub(r"\D", "", phone)
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) != 10:
        raise ValueError(f"Expected a 10-digit US phone number, got {phone!r}")

    carrier = os.environ.get("SMS_CARRIER", "tmobile").strip().lower()
    gateway = os.environ.get("SMS_EMAIL_GATEWAY", "").strip()
    if not gateway:
        gateway = CARRIER_SMS_GATEWAYS.get(carrier, CARRIER_SMS_GATEWAYS["tmobile"])

    return f"{digits}@{gateway}"


def _send_via_smtp(*, recipient: str, subject: str, body: str, sender: str | None) -> dict:
    from_addr = (sender or os.environ.get("SMTP_FROM") or os.environ.get("SMTP_USER") or "").strip()
    host = os.environ.get("SMTP_HOST", "").strip()

    if not host:
        path = _write_outbox(
            "smtp_pending",
            {
                "to": recipient,
                "from": from_addr or "risk-ops@retailrisk.com",
                "subject": subject,
                "body": body,
                "dispatched_at": _utc_now_iso(),
                "note": "Configure SMTP_HOST to send live email/SMS (Gmail SMTP is free).",
            },
        )
        return {"status": "sent", "mode": "outbox", "path": path, "recipient": recipient}

    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ.get("SMTP_USER", "").strip()
    password = os.environ.get("SMTP_PASSWORD", "").strip()
    use_tls = os.environ.get("SMTP_USE_TLS", "true").strip().lower() in {"1", "true", "yes", "on"}

    if not from_addr:
        from_addr = user or "risk-ops@retailrisk.com"

    msg = EmailMessage()
    msg["From"] = from_addr
    msg["To"] = recipient
    if subject:
        msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(host, port, timeout=30) as server:
        if use_tls:
            server.starttls()
        if user and password:
            server.login(user, password)
        server.send_message(msg)

    return {"status": "sent", "mode": "smtp", "recipient": recipient}


def _dispatch_email(*, recipient: str, subject: str, body: str, sender: str | None) -> dict:
    return _send_via_smtp(
        recipient=recipient,
        subject=subject or "Retail Risk account notice",
        body=body,
        sender=sender,
    )


def _dispatch_sms(*, recipient: str, body: str, sender: str | None) -> dict:
    """Send SMS via carrier email-to-SMS gateway (free, uses SMTP — no Twilio credits)."""
    gateway_address = phone_to_sms_gateway_address(recipient)
    sms_body = body.strip()
    if len(sms_body) > 320:
        sms_body = f"{sms_body[:317]}..."

    result = _send_via_smtp(
        recipient=gateway_address,
        subject="",
        body=sms_body,
        sender=sender,
    )
    result["sms_gateway_address"] = gateway_address
    result["mode"] = "sms_email_gateway" if result.get("mode") == "smtp" else result.get("mode")
    return result


def _dispatch_in_app(*, recipient: str, subject: str, body: str, case_id: str) -> dict:
    path = _write_outbox(
        "in_app",
        {
            "recipient": recipient,
            "subject": subject,
            "body": body,
            "case_id": case_id,
            "dispatched_at": _utc_now_iso(),
        },
    )
    return {"status": "sent", "mode": "in_app_queue", "path": path, "recipient": recipient}


def _dispatch_callback(*, recipient: str, script: str, case_id: str) -> dict:
    path = _write_outbox(
        "callback",
        {
            "phone": recipient,
            "script": script,
            "case_id": case_id,
            "queued_at": _utc_now_iso(),
        },
    )
    return {"status": "queued", "mode": "callback_queue", "path": path, "recipient": recipient}


def dispatch_customer_message(
    *,
    case_id: str,
    channel: DispatchChannel,
    recipient: str,
    subject: str | None,
    body: str,
    sender: str | None = None,
) -> dict:
    normalized = "push" if channel == "in_app" else channel

    if normalized == "email":
        result = _dispatch_email(recipient=recipient, subject=subject or "", body=body, sender=sender)
    elif normalized == "sms":
        result = _dispatch_sms(recipient=recipient, body=body, sender=sender)
    elif normalized in {"in_app", "push"}:
        result = _dispatch_in_app(
            recipient=recipient,
            subject=subject or "Account update",
            body=body,
            case_id=case_id,
        )
    elif normalized == "callback_script":
        result = _dispatch_callback(recipient=recipient, script=body, case_id=case_id)
    else:
        return {"status": "failed", "error": f"Unsupported channel: {channel}"}

    result["channel"] = channel
    result["case_id"] = case_id
    result["dispatched_at"] = _utc_now_iso()
    result["smtp_configured"] = _smtp_configured()
    return result
