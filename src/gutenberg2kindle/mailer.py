"""SMTP delivery of an EPUB attachment to a Kindle personal documents address."""
from __future__ import annotations

import logging
import smtplib
import ssl
import time
from email.message import EmailMessage

from gutenberg2kindle.config import Config

log = logging.getLogger(__name__)

# Uploading a multi-megabyte attachment over slow upstream bandwidth can easily
# exceed 30 seconds; 120s gives a 5 MB EPUB room over ~1 Mbps uplink.
SMTP_TIMEOUT = 120


class MailerError(Exception):
    """SMTP or network failure during email delivery."""


def _build_message(
    cfg: Config,
    *,
    to: str,
    subject: str,
    body: str,
    attachment_bytes: bytes | None,
    attachment_filename: str | None,
) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = cfg.sender_email
    msg["To"] = to
    msg["Subject"] = subject or ""
    msg.set_content(body or "")
    if attachment_bytes is not None and attachment_filename is not None:
        msg.add_attachment(
            attachment_bytes,
            maintype="application",
            subtype="epub+zip",
            filename=attachment_filename,
        )
    return msg


def send_with_attachment(
    cfg: Config,
    *,
    to: str,
    subject: str,
    body: str,
    attachment_bytes: bytes | None,
    attachment_filename: str | None,
) -> None:
    errors = cfg.validate()
    if errors:
        raise MailerError("Config is incomplete: " + "; ".join(errors))

    msg = _build_message(
        cfg,
        to=to,
        subject=subject,
        body=body,
        attachment_bytes=attachment_bytes,
        attachment_filename=attachment_filename,
    )
    t0 = time.monotonic()
    try:
        with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=SMTP_TIMEOUT) as s:
            s.ehlo()
            s.starttls(context=ssl.create_default_context())
            s.ehlo()
            s.login(cfg.smtp_user, cfg.smtp_password)
            s.send_message(msg)
    except smtplib.SMTPAuthenticationError as e:
        raise MailerError(
            f"SMTP authentication failed for {cfg.smtp_user}. "
            "If you're using Gmail, generate an app password at "
            "https://myaccount.google.com/apppasswords."
        ) from e
    except smtplib.SMTPException as e:
        raise MailerError(f"SMTP error: {e}") from e
    except OSError as e:
        raise MailerError(
            f"Network error contacting {cfg.smtp_host}:{cfg.smtp_port}: {e}"
        ) from e
    log.info("Email sent to %s in %.1fs", to, time.monotonic() - t0)
