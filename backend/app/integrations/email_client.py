"""Sending email over SMTP (for example Gmail with an app password).

Only the backend sends email; the SMTP password never reaches the frontend.
"""

import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
from typing import Protocol

from app.core.config import Settings

logger = logging.getLogger(__name__)


class Mailer(Protocol):
    def send(self, *, to: str, subject: str, text: str, html: str | None = None) -> None: ...


class SmtpMailer:
    """Sends through an SMTP server with STARTTLS (encrypted) and a username/password login."""

    def __init__(self, settings: Settings):
        self._host = settings.smtp_host
        self._port = settings.smtp_port
        self._username = settings.smtp_username or ""
        self._password = settings.smtp_password.get_secret_value() if settings.smtp_password else ""
        self._sender = settings.smtp_from or self._username
        self._timeout = settings.smtp_timeout_seconds

    def send(self, *, to: str, subject: str, text: str, html: str | None = None) -> None:
        msg = EmailMessage()
        msg["From"] = formataddr(("Mogo", self._sender))
        msg["To"] = to
        msg["Subject"] = subject
        # Real mail programs always set these; missing ones are a classic spam-filter signal.
        msg["Date"] = formatdate(localtime=True)
        msg["Message-ID"] = make_msgid(domain=self._sender.rpartition("@")[2] or None)
        msg.set_content(text)
        if html:
            msg.add_alternative(html, subtype="html")
        with smtplib.SMTP(self._host, self._port, timeout=self._timeout) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            smtp.login(self._username, self._password)
            smtp.send_message(msg)


class DisabledMailer:
    """Used when SMTP isn't set up: nothing is sent, and the log says why."""

    def send(self, *, to: str, subject: str, text: str, html: str | None = None) -> None:
        logger.warning("Email is not configured (set SMTP_USERNAME and SMTP_PASSWORD): not sending '%s'", subject)


def create_mailer(settings: Settings) -> Mailer:
    return SmtpMailer(settings) if settings.email_configured else DisabledMailer()
