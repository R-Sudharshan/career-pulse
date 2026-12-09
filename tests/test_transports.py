import json
from unittest.mock import Mock

from backend.notify import email, telegram


def test_smtp_timeout_depends_on_delivery_stage(monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "smtp.example.org")
    monkeypatch.setenv("SMTP_FROM", "alerts@example.org")
    smtp = Mock()
    connect = Mock(return_value=smtp, side_effect=TimeoutError())
    monkeypatch.setattr(email.smtplib, "SMTP", connect)
    assert email.send("alice@example.org", "Digest", "One job") == "retry"
    connect.side_effect = None
    smtp.send_message.side_effect = TimeoutError()
    assert email.send("alice@example.org", "Digest", "One job") == "uncertain"
    smtp.send_message.side_effect = None
    assert email.send("alice@example.org", "Digest", "One job") == "sent"
    assert smtp.send_message.call_args.args[0]["To"] == "alice@example.org"


def test_telegram_acceptance_rejection_and_lost_response(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:test")
    conn = Mock()
    monkeypatch.setattr(telegram, "HTTPSConnection", Mock(return_value=conn))
    response = conn.getresponse.return_value
    response.status = 429
    assert telegram.send("42", "Alert", "One job") == "retry"
    response.status = 200
    response.read.return_value = b'{"ok":true}'
    assert telegram.send("42", "Alert", "One job") == "sent"
    assert json.loads(conn.request.call_args.args[2])["chat_id"] == "42"
    conn.getresponse.side_effect = TimeoutError()
    assert telegram.send("42", "Alert", "One job") == "uncertain"
