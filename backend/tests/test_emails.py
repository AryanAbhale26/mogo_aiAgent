"""The shared email design and the SMTP message itself."""

import smtplib

from app.core.config import Settings
from app.integrations.email_client import SmtpMailer
from app.integrations.email_templates import Email, render


def sample(**overrides):
    values = dict(subject="Subject", title="A title", preheader="Preview line", paragraphs=["Hello there."],
                  details=[("Label", "Value")], button=("Do it", "https://mogo.example/reset?token=abc&x=1"),
                  note="Expires soon.")
    return Email(**(values | overrides))


def test_html_has_the_button_a_fallback_link_and_the_details():
    _, html = render(sample())
    assert html.count('href="https://mogo.example/reset?token=abc&amp;x=1"') == 2  # button + copy-paste link
    assert "Button not working?" in html and "Label" in html and "Value" in html
    assert "Preview line" in html and "Expires soon." in html


def test_plain_text_version_has_everything_without_html():
    text, _ = render(sample())
    assert "A title" in text and "Hello there." in text and "Label  Value" in text
    assert "https://mogo.example/reset?token=abc&x=1" in text and "<" not in text


def test_values_are_escaped():
    _, html = render(sample(title="<script>alert(1)</script>", details=[("Name", "<b>x</b>")]))
    assert "<script>" not in html and "&lt;script&gt;" in html and "&lt;b&gt;x&lt;/b&gt;" in html


def test_smtp_message_has_date_and_message_id(monkeypatch):
    sent = {}

    class FakeSMTP:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def starttls(self, **kwargs):
            pass

        def login(self, user, password):
            pass

        def send_message(self, msg):
            sent["msg"] = msg

    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    settings = Settings(_env_file=None, smtp_username="sender@gmail.com", smtp_password="app-password")
    SmtpMailer(settings).send(to="owner@example.com", subject="Hi", text="Plain", html="<p>Html</p>")
    msg = sent["msg"]
    assert msg["From"] == "Mogo <sender@gmail.com>" and msg["Date"] and msg["Message-ID"].endswith("@gmail.com>")
    assert msg.get_body(("plain",)).get_content().strip() == "Plain"
    assert "<p>Html</p>" in msg.get_body(("html",)).get_content()
