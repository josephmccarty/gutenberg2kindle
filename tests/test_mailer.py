import smtplib
from unittest.mock import MagicMock, patch

import pytest

from gutenberg2kindle.config import Config
from gutenberg2kindle.mailer import MailerError, send_with_attachment


def _cfg() -> Config:
    return Config(
        kindle_email="me_xxx@kindle.com",
        sender_email="me@example.com",
        smtp_host="smtp.example.com",
        smtp_port=587,
        smtp_user="me@example.com",
        smtp_password="hunter2",
    )


@patch("gutenberg2kindle.mailer.smtplib.SMTP")
def test_sends_epub_with_correct_mime(smtp_cls):
    smtp = MagicMock()
    smtp_cls.return_value.__enter__.return_value = smtp

    send_with_attachment(
        _cfg(),
        to="me_xxx@kindle.com",
        subject="",
        body="",
        attachment_bytes=b"epubdata",
        attachment_filename="Book.epub",
    )

    smtp.login.assert_called_once_with("me@example.com", "hunter2")
    msg = smtp.send_message.call_args.args[0]
    assert msg["From"] == "me@example.com"
    assert msg["To"] == "me_xxx@kindle.com"
    attachments = list(msg.iter_attachments())
    assert len(attachments) == 1
    att = attachments[0]
    assert att.get_content_type() == "application/epub+zip"
    assert att.get_filename() == "Book.epub"
    assert att.get_payload(decode=True) == b"epubdata"


@patch("gutenberg2kindle.mailer.smtplib.SMTP")
def test_sends_test_message_without_attachment(smtp_cls):
    smtp = MagicMock()
    smtp_cls.return_value.__enter__.return_value = smtp

    send_with_attachment(
        _cfg(),
        to="me_xxx@kindle.com",
        subject="hi",
        body="body",
        attachment_bytes=None,
        attachment_filename=None,
    )

    msg = smtp.send_message.call_args.args[0]
    assert list(msg.iter_attachments()) == []


@patch("gutenberg2kindle.mailer.smtplib.SMTP")
def test_auth_failure_raises_mailer_error(smtp_cls):
    smtp = MagicMock()
    smtp.login.side_effect = smtplib.SMTPAuthenticationError(535, b"bad")
    smtp_cls.return_value.__enter__.return_value = smtp

    with pytest.raises(MailerError) as exc:
        send_with_attachment(
            _cfg(),
            to="x",
            subject="",
            body="",
            attachment_bytes=None,
            attachment_filename=None,
        )
    assert "authentication" in str(exc.value).lower()


@patch("gutenberg2kindle.mailer.smtplib.SMTP")
def test_network_error_raises_mailer_error(smtp_cls):
    smtp_cls.side_effect = OSError("connection refused")
    with pytest.raises(MailerError) as exc:
        send_with_attachment(
            _cfg(),
            to="x",
            subject="",
            body="",
            attachment_bytes=None,
            attachment_filename=None,
        )
    assert "Network error" in str(exc.value)


def test_incomplete_config_rejected():
    cfg = Config()
    with pytest.raises(MailerError) as exc:
        send_with_attachment(
            cfg,
            to="x",
            subject="",
            body="",
            attachment_bytes=None,
            attachment_filename=None,
        )
    assert "incomplete" in str(exc.value).lower()
