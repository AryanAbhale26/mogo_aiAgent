"""The public demo account: what it may do, the used-up email, and the one-click reset link."""

import re
from datetime import timedelta

import pytest

from app.database.mongodb import utcnow
from app.services import user_service
from tests.conftest import add_user, login
from tests.test_documents import LEAVE_TEXT, VPN_TEXT, upload

OWNER = "owner@example.com"


@pytest.fixture
def settings(settings):
    settings.demo_notify_email = OWNER
    return settings


def make_demo(db, limit=4):
    """A demo ADMIN in company Acme, next to a real admin who owns the sample documents."""
    add_user(db, email="admin@example.com", role="ADMIN")
    add_user(db, email="demo@example.com", role="ADMIN")
    db.users.update_one({"email": "demo@example.com"}, {"$set": {"is_demo": True}})
    user_service.set_question_limit(db, email="demo@example.com", limit=limit)


def ask(client, headers):
    return client.post("/api/chat", headers=headers, json={"question": "VPN fails"})


def use_up(client, headers, limit=4):
    for _ in range(limit):
        assert ask(client, headers).status_code == 200


def reset_token(mailer) -> str:
    mail = [m for m in mailer.sent if m["to"] == OWNER][-1]
    return re.search(r"demo-reset\?token=([\w-]+)", mail["text"]).group(1)


# --- what the demo account may and may not do ---------------------------------------------

@pytest.mark.parametrize("method, path", [
    ("get", "/api/admin/users"),
    ("post", "/api/admin/users"),
    ("get", "/api/admin/audit-logs"),
    ("get", "/api/admin/dashboard"),
    ("get", "/api/admin/settings"),
    ("get", "/api/admin/evals/cases"),
    ("post", "/api/admin/evals/runs"),
])
def test_demo_cannot_open_admin_only_pages(client, db, method, path):
    make_demo(db)
    resp = getattr(client, method)(path, headers=login(client, "demo@example.com"))
    assert resp.status_code == 403 and "demo" in resp.json()["detail"]


def test_real_admin_still_can(client, db):
    make_demo(db)
    headers = login(client, "admin@example.com")
    assert client.get("/api/admin/users", headers=headers).status_code == 200
    assert client.get("/api/admin/dashboard", headers=headers).status_code == 200


def test_demo_can_upload_only_two_documents(client, db, settings):
    settings.demo_max_uploads = 2
    make_demo(db)
    headers = login(client, "demo@example.com")
    first = upload(client, headers, ("vpn.txt", VPN_TEXT.encode()), ("leave.txt", LEAVE_TEXT.encode()))
    assert [r["error"] for r in first.json()] == [None, None]
    third = upload(client, headers, ("more.txt", (VPN_TEXT + "extra").encode())).json()[0]
    assert "allows 2 uploaded documents" in third["error"]


def test_demo_files_have_a_smaller_size_limit(client, db, settings):
    settings.demo_max_upload_mb = 0  # anything is too big
    make_demo(db)
    result = upload(client, login(client, "demo@example.com"), ("vpn.txt", VPN_TEXT.encode())).json()[0]
    assert result["error"] and result["document"] is None


def test_demo_can_only_touch_its_own_documents(client, db):
    make_demo(db)
    sample = upload(client, login(client, "admin@example.com"), ("vpn.txt", VPN_TEXT.encode())).json()[0]
    sample_id = sample["document"]["id"]
    demo = login(client, "demo@example.com")
    assert client.delete(f"/api/admin/documents/{sample_id}", headers=demo).status_code == 404
    assert client.post(f"/api/admin/documents/{sample_id}/retry", headers=demo).status_code == 404
    own = upload(client, demo, ("leave.txt", LEAVE_TEXT.encode())).json()[0]["document"]["id"]
    assert client.delete(f"/api/admin/documents/{own}", headers=demo).status_code == 204
    # The sample is still there for the real admin
    assert client.get("/api/admin/documents", headers=login(client, "admin@example.com")).json()["total"] == 1


def test_demo_only_sees_its_own_documents_but_chat_uses_all(client, db, knowledge_base):
    make_demo(db)
    admin = login(client, "admin@example.com")
    sample_id = upload(client, admin, ("vpn.txt", VPN_TEXT.encode())).json()[0]["document"]["id"]
    demo = login(client, "demo@example.com")
    own_id = upload(client, demo, ("leave.txt", LEAVE_TEXT.encode())).json()[0]["document"]["id"]

    listed = client.get("/api/admin/documents", headers=demo).json()
    assert [d["id"] for d in listed["items"]] == [own_id] and listed["total"] == 1
    assert client.get(f"/api/admin/documents/{sample_id}", headers=demo).status_code == 404
    assert client.get(f"/api/admin/documents/{sample_id}/file", headers=demo).status_code == 404
    assert client.get(f"/api/admin/documents/{own_id}", headers=demo).status_code == 200
    jobs = client.get("/api/admin/ingestion-jobs", headers=demo).json()["items"]
    assert {j["document_id"] for j in jobs} == {own_id}

    # The real admin still sees both
    assert client.get("/api/admin/documents", headers=admin).json()["total"] == 2
    # ...and the demo's chat still answers from the sample document
    answer = client.post("/api/chat", headers=demo, json={"question": "VPN connects but sites do not load"}).json()
    assert answer["source_used"] == "private_kb"


def test_me_says_it_is_the_demo(client, db):
    make_demo(db)
    me = client.get("/api/auth/me", headers=login(client, "demo@example.com")).json()
    assert me["is_demo"] is True and me["role"] == "ADMIN"


# --- the used-up email -----------------------------------------------------------------------

def test_last_question_emails_the_owner_once(client, db, mailer):
    make_demo(db, limit=2)
    headers = login(client, "demo@example.com")
    ask(client, headers)
    assert mailer.sent == []
    ask(client, headers)
    assert [m["to"] for m in mailer.sent] == [OWNER]
    assert "used all 2 questions" in mailer.sent[0]["text"]
    assert "/demo-reset?token=" in mailer.sent[0]["text"]
    assert ask(client, headers).status_code == 403
    assert len(mailer.sent) == 1  # blocked questions don't send more emails


def test_limited_but_non_demo_account_sends_no_email(client, db, mailer):
    add_user(db, email="emp@example.com")
    user_service.set_question_limit(db, email="emp@example.com", limit=1)
    ask(client, login(client, "emp@example.com"))
    assert mailer.sent == []


def test_no_owner_email_configured_means_no_email(client, db, mailer, settings):
    settings.demo_notify_email = None
    make_demo(db, limit=1)
    ask(client, login(client, "demo@example.com"))
    assert mailer.sent == []


# --- the reset link --------------------------------------------------------------------------

def test_opening_the_link_only_shows_a_preview(client, db, mailer):
    make_demo(db, limit=1)
    headers = login(client, "demo@example.com")
    upload(client, headers, ("leave.txt", LEAVE_TEXT.encode()))
    ask(client, headers)
    token = reset_token(mailer)
    for _ in range(2):  # an email scanner opening the link twice changes nothing
        preview = client.get("/api/demo/reset", params={"token": token})
        assert preview.status_code == 200
    assert preview.json() == {"email": "demo@example.com", "question_limit": 1, "questions_left": 0,
                              "documents": 1, "conversations": 1}


def test_reset_wipes_demo_data_keeps_samples_and_refills(client, db, mailer):
    make_demo(db, limit=1)
    upload(client, login(client, "admin@example.com"), ("vpn.txt", VPN_TEXT.encode()))
    demo = login(client, "demo@example.com")
    upload(client, demo, ("leave.txt", LEAVE_TEXT.encode()))
    ask(client, demo)

    result = client.post("/api/demo/reset", json={"token": reset_token(mailer)})
    assert result.status_code == 200
    assert result.json() == {"documents_deleted": 1, "documents_kept": 0, "conversations_deleted": 1,
                             "questions_left": 1}
    demo_id = str(user_service.get_by_email(db, "demo@example.com")["_id"])
    assert db.documents.count_documents({}) == 1  # the real admin's sample stays
    assert db.documents.count_documents({"uploaded_by": demo_id}) == 0
    assert db.chat_sessions.count_documents({"user_id": demo_id}) == 0
    assert db.chat_messages.count_documents({}) == 0
    assert ask(client, demo).status_code == 200  # can ask again
    assert db.audit_logs.count_documents({"action": "demo.reset"}) == 1


def test_reset_link_works_once(client, db, mailer):
    make_demo(db, limit=1)
    ask(client, login(client, "demo@example.com"))
    token = reset_token(mailer)
    assert client.post("/api/demo/reset", json={"token": token}).status_code == 200
    again = client.post("/api/demo/reset", json={"token": token})
    assert again.status_code == 400 and "already used" in again.json()["detail"]
    assert client.get("/api/demo/reset", params={"token": token}).status_code == 400


def test_expired_or_made_up_links_are_refused(client, db, mailer):
    make_demo(db, limit=1)
    ask(client, login(client, "demo@example.com"))
    token = reset_token(mailer)
    db.demo_reset_tokens.update_many({}, {"$set": {"expires_at": utcnow() - timedelta(seconds=1)}})
    assert client.post("/api/demo/reset", json={"token": token}).status_code == 400
    assert client.post("/api/demo/reset", json={"token": "made-up-token-123"}).status_code == 400


def test_only_a_hash_of_the_reset_token_is_stored(client, db, mailer):
    make_demo(db, limit=1)
    ask(client, login(client, "demo@example.com"))
    assert reset_token(mailer) not in str(list(db.demo_reset_tokens.find()))
