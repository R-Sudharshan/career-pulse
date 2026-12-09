import json
import logging
import os
import re
from http.client import HTTPException, HTTPSConnection

TIMEOUT = 10
log = logging.getLogger(__name__)


def send(destination: str, subject: str, text: str) -> str:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    if not re.fullmatch(r"\d+:[A-Za-z0-9_-]+", token):
        return "retry"
    payload = json.dumps(
        {
            "chat_id": destination,
            "text": f"{subject}\n\n{text}",
            "link_preview_options": {"is_disabled": True},
        }
    )
    conn = HTTPSConnection("api.telegram.org", timeout=TIMEOUT)
    status = "retry"
    try:
        conn.connect()
        status = "uncertain"
        conn.request(
            "POST",
            f"/bot{token}/sendMessage",
            payload,
            {"Content-Type": "application/json"},
        )
        response = conn.getresponse()
        if 400 <= response.status < 500:
            return "retry"
        if response.status == 200 and json.loads(response.read()).get("ok") is True:
            return "sent"
    except (OSError, HTTPException, ValueError) as exc:
        log.warning("Telegram delivery interrupted (%s)", type(exc).__name__)
    finally:
        conn.close()
    return status
