"""The demo login is shared by every visitor: each sign-in must only see its own conversations."""

import pytest

from app.services import user_service
from tests.conftest import add_user, login


@pytest.fixture
def settings(settings):
    settings.demo_notify_email = "owner@example.com"
    return settings


def make_demo(db, limit=10):
    add_user(db, email="demo@example.com", role="ADMIN")
    db.users.update_one({"email": "demo@example.com"}, {"$set": {"is_demo": True}})
    user_service.set_question_limit(db, email="demo@example.com", limit=limit)


def ask(client, headers, question):
    resp = client.post("/api/chat", headers=headers, json={"question": question})
    assert resp.status_code == 200, resp.text
    return resp.json()["session_id"]


def titles(client, headers):
    return [s["title"] for s in client.get("/api/chat/sessions", headers=headers).json()["items"]]


def test_each_demo_visitor_sees_only_their_own_chats(make_client, db):
    make_demo(db)
    with make_client() as first, make_client() as second:
        a = login(first, "demo@example.com")
        b = login(second, "demo@example.com")
        ask(first, a, "Visitor one question")
        ask(second, b, "Visitor two question")
        assert titles(first, a) == ["Visitor one question"]
        assert titles(second, b) == ["Visitor two question"]


def test_a_visitor_cannot_open_continue_or_delete_another_visitors_chat(make_client, db):
    make_demo(db)
    with make_client() as first, make_client() as second:
        a = login(first, "demo@example.com")
        b = login(second, "demo@example.com")
        sid = ask(first, a, "Private question")
        assert second.get(f"/api/chat/sessions/{sid}", headers=b).status_code == 404
        cont = second.post("/api/chat", headers=b, json={"question": "hijack", "session_id": sid})
        assert cont.status_code == 404
        assert second.delete(f"/api/chat/sessions/{sid}", headers=b).status_code == 404
        assert first.get(f"/api/chat/sessions/{sid}", headers=a).status_code == 200


def test_a_new_demo_sign_in_starts_with_an_empty_history(make_client, db):
    make_demo(db)
    with make_client() as c:
        ask(c, login(c, "demo@example.com"), "Earlier visitor")
    with make_client() as c:
        assert titles(c, login(c, "demo@example.com")) == []


def test_refreshing_keeps_the_same_visit(client, db):
    make_demo(db)
    headers = login(client, "demo@example.com")
    ask(client, headers, "Before refresh")
    refreshed = client.post("/api/auth/refresh")
    assert refreshed.status_code == 200
    new_headers = {"Authorization": f"Bearer {refreshed.json()['access_token']}"}
    assert titles(client, new_headers) == ["Before refresh"]


def test_normal_accounts_still_see_all_their_chats_from_any_sign_in(make_client, db):
    add_user(db)
    with make_client() as c:
        ask(c, login(c, "emp@example.com"), "From the laptop")
    with make_client() as c:
        assert titles(c, login(c, "emp@example.com")) == ["From the laptop"]


def test_demo_reset_clears_chats_from_every_visit(make_client, db, mailer):
    make_demo(db, limit=2)
    with make_client() as first, make_client() as second:
        ask(first, login(first, "demo@example.com"), "Visit one")
        ask(second, login(second, "demo@example.com"), "Visit two")  # last question: owner is emailed
    token = mailer.sent[-1]["text"].split("demo-reset?token=")[1].split()[0]
    with make_client() as c:
        assert c.get("/api/demo/reset", params={"token": token}).json()["conversations"] == 2
        result = c.post("/api/demo/reset", json={"token": token}).json()
    assert result["conversations_deleted"] == 2
    assert db.chat_sessions.count_documents({}) == 0 and db.chat_messages.count_documents({}) == 0
