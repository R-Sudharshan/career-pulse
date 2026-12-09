import logging
import os
import smtplib
import ssl
from email.message import EmailMessage

TIMEOUT = 10
log = logging.getLogger(__name__)


def send(destination: str, subject: str, text: str) -> str:
    host, sender = os.getenv("SMTP_HOST"), os.getenv("SMTP_FROM")
    if not host or not sender:
        return "retry"
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = sender, destination, subject
    message.set_content(text)
    smtp = None
    status = "retry"
    try:
        smtp = smtplib.SMTP(host, int(os.getenv("SMTP_PORT") or "587"), timeout=TIMEOUT)
        smtp.starttls(context=ssl.create_default_context())
        if username := os.getenv("SMTP_USERNAME"):
            smtp.login(username, os.getenv("SMTP_PASSWORD", ""))
        status = "uncertain"
        smtp.send_message(message)
        return "sent"
    except (smtplib.SMTPResponseException, smtplib.SMTPRecipientsRefused):
        log.warning("SMTP rejected notification")
        return "retry"
    except (OSError, ValueError) as exc:
        log.warning("SMTP delivery interrupted (%s)", type(exc).__name__)
        return status
    finally:
        if smtp:
            smtp.close()
