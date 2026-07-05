from __future__ import annotations

import pytest

from risk_intelligence_ai.platform.dispatch.service import (
    dispatch_customer_message,
    phone_to_sms_gateway_address,
)


def test_phone_to_sms_gateway_address_tmobile_default(monkeypatch):
    monkeypatch.setenv("SMS_CARRIER", "tmobile")
    assert phone_to_sms_gateway_address("+1 (555) 014-8821") == "5550148821@tmomail.net"


def test_phone_to_sms_gateway_address_verizon(monkeypatch):
    monkeypatch.setenv("SMS_CARRIER", "verizon")
    assert phone_to_sms_gateway_address("5550144410") == "5550144410@vtext.com"


def test_dispatch_email_writes_outbox(tmp_path, monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.setenv("DISPATCH_OUTBOX_PATH", str(tmp_path))

    result = dispatch_customer_message(
        case_id="case_001",
        channel="email",
        recipient="jordan.miller@example.com",
        subject="Test subject",
        body="Hello Jordan",
        sender="test@retailrisk.com",
    )

    assert result["status"] == "sent"
    assert result["mode"] == "outbox"
    assert "path" in result


def test_dispatch_sms_uses_email_gateway_outbox(tmp_path, monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.setenv("DISPATCH_OUTBOX_PATH", str(tmp_path))
    monkeypatch.setenv("SMS_CARRIER", "att")

    result = dispatch_customer_message(
        case_id="case_002",
        channel="sms",
        recipient="+15550144410",
        subject=None,
        body="Short SMS body",
    )

    assert result["status"] == "sent"
    assert result["channel"] == "sms"
    assert result["sms_gateway_address"] == "5550144410@txt.att.net"


def test_dispatch_callback_queues(tmp_path, monkeypatch):
    monkeypatch.setenv("DISPATCH_OUTBOX_PATH", str(tmp_path))

    result = dispatch_customer_message(
        case_id="case_001",
        channel="callback_script",
        recipient="+15550148821",
        subject="Callback",
        body="Agent script text",
    )

    assert result["status"] == "queued"
    assert result["mode"] == "callback_queue"
