import re
from datetime import timedelta

import pytest

from app.api import dependencies
from app.core.config import Settings
from app.database.mongodb import utcnow
from app.integrations.email_client import DisabledMailer, SmtpMailer, create_mailer
from tests.conftest import PASSWORD, add_user

NEW = "brand-new-password-42"


def ask_for_link(client, email="emp@example.com"):
    return client.post("/api/auth/forgot-password", json={"email": email})


def reset(client, token, password=NEW):
    return client.post("/api/auth/reset-password", json={"token": token, "new_password": password})


def token_from(mailer) -> str:
    return re.search(r"reset-password\?token=([\w-]+)", mailer.sent[-1]["text"]).group(1)


def test_known_email_gets_a_link_and_can_reset(client, db, mailer):
    add_user(db, email="emp@example.com", name="Asha")
    resp = ask_for_link(client)
    assert resp.status_code == 202
    assert len(mailer.sent) == 1
    mail = mailer.sent[0]
    assert mail["to"] == "emp@example.com" and "Asha" in mail["text"]
    assert "http://localhost:5173/reset-password?token=" in mail["text"]

    assert reset(client, token_from(mailer)).status_code == 204
    assert client.post("/api/auth/login", json={"email": "emp@example.com", "password": PASSWORD}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "emp@example.com", "password": NEW}).status_code == 200
    assert db.audit_logs.count_documents({"action": "auth.password_reset_completed"}) == 1


def test_unknown_and_known_emails_get_the_same_answer(client, db, mailer):
    add_user(db)
    known = ask_for_link(client, "emp@example.com")
    unknown = ask_for_link(client, "ghost@example.com")
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()
    assert [m["to"] for m in mailer.sent] == ["emp@example.com"]


def test_deactivated_user_gets_no_email(client, db, mailer):
    add_user(db, active=False)
    assert ask_for_link(client).status_code == 202
    assert mailer.sent == []


def test_link_works_only_once(client, db, mailer):
    add_user(db)
    ask_for_link(client)
    token = token_from(mailer)
    assert client.post("/api/auth/reset-password", json={"token": token, "new_password": NEW}).status_code == 204
    again = client.post("/api/auth/reset-password", json={"token": token, "new_password": NEW + "x"})
    assert again.status_code == 400 and "invalid or has expired" in again.json()["detail"]


def test_asking_again_cancels_the_older_link(client, db, mailer):
    add_user(db)
    ask_for_link(client)
    first = token_from(mailer)
    ask_for_link(client)
    assert client.post("/api/auth/reset-password", json={"token": first, "new_password": NEW}).status_code == 400
    assert reset(client, token_from(mailer)).status_code == 204


def test_expired_link_is_refused(client, db, mailer):
    add_user(db)
    ask_for_link(client)
    db.password_reset_tokens.update_many({}, {"$set": {"expires_at": utcnow() - timedelta(seconds=1)}})
    assert reset(client, token_from(mailer)).status_code == 400


def test_a_too_short_password_does_not_use_up_the_link(client, db, mailer):
    add_user(db)
    ask_for_link(client)
    token = token_from(mailer)
    short = client.post("/api/auth/reset-password", json={"token": token, "new_password": "short"})
    assert short.status_code == 400 and "at least 10" in short.json()["detail"]
    assert client.post("/api/auth/reset-password", json={"token": token, "new_password": NEW}).status_code == 204


def test_reset_signs_out_other_sessions(client, db, mailer):
    add_user(db)
    client.post("/api/auth/login", json={"email": "emp@example.com", "password": PASSWORD})
    ask_for_link(client)
    reset(client, token_from(mailer))
    assert client.post("/api/auth/refresh").status_code == 401


def test_only_a_hash_of_the_token_is_stored(client, db, mailer):
    add_user(db)
    ask_for_link(client)
    stored = db.password_reset_tokens.find_one()
    assert stored["token_hash"] != token_from(mailer)
    assert token_from(mailer) not in str(stored)


def test_requests_are_rate_limited(client, db, monkeypatch):
    monkeypatch.setattr(dependencies, "password_reset_limiter", dependencies.RateLimiter(2, "slow down"))
    assert ask_for_link(client).status_code == 202
    assert ask_for_link(client).status_code == 202
    assert ask_for_link(client).status_code == 429


def test_a_failing_mail_server_does_not_break_the_request(make_client, db, mailer):
    def broken(**kwargs):
        raise ConnectionError("smtp down")

    mailer.send = broken
    add_user(db)
    with make_client() as c:
        assert ask_for_link(c).status_code == 202


@pytest.mark.parametrize("username, password, expected", [
    ("me@gmail.com", "app-password", SmtpMailer),
    (None, None, DisabledMailer),
    ("me@gmail.com", "", DisabledMailer),
])
def test_mailer_is_chosen_from_settings(username, password, expected):
    settings = Settings(_env_file=None, smtp_username=username, smtp_password=password)
    assert isinstance(create_mailer(settings), expected)
