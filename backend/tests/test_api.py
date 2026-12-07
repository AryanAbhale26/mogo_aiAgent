from fastapi.testclient import TestClient

from app.agents.models import LLMBusyError
from app.api import dependencies
from app.main import create_app
from tests.conftest import add_user, login, make_service
from tests.fakes import FakeLLM


def test_health_and_ready(client):
    assert client.get("/health").json() == {"status": "ok"}
    ready = client.get("/ready")
    assert ready.status_code == 200
    assert ready.json()["checks"] == {"database": "ok", "agent": "ok", "knowledge_base": "ok"}


def test_chat_needs_sign_in(client):
    assert client.post("/api/chat", json={"question": "VPN fails"}).status_code == 401


def test_chat_answers_and_saves_the_conversation(client, db):
    add_user(db)
    headers = login(client, "emp@example.com")
    resp = client.post("/api/chat", headers=headers, json={"question": "VPN fails"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["source_used"] == "private_kb" and body["citations"][0]["title"] == "it-policy.pdf"

    session = client.get(f"/api/chat/sessions/{body['session_id']}", headers=headers).json()
    assert session["title"] == "VPN fails"
    assert [m["role"] for m in session["messages"]] == ["user", "assistant"]
    assert session["messages"][1]["citations"][0]["title"] == "it-policy.pdf"
    assert session["messages"][1]["trace"][0]["node"] == "input_guard"

    again = client.post(
        "/api/chat", headers=headers, json={"question": "Still broken", "session_id": body["session_id"]}
    )
    assert again.json()["session_id"] == body["session_id"]
    assert len(client.get(f"/api/chat/sessions/{body['session_id']}", headers=headers).json()["messages"]) == 4


def test_users_only_see_their_own_conversations(client, db):
    add_user(db, email="a@example.com")
    add_user(db, email="b@example.com")
    a, b = login(client, "a@example.com"), login(client, "b@example.com")
    sid = client.post("/api/chat", headers=a, json={"question": "my secret laptop issue"}).json()["session_id"]

    assert client.get(f"/api/chat/sessions/{sid}", headers=b).status_code == 404
    assert client.delete(f"/api/chat/sessions/{sid}", headers=b).status_code == 404
    assert client.post("/api/chat", headers=b, json={"question": "hi", "session_id": sid}).status_code == 404
    assert client.get("/api/chat/sessions", headers=b).json()["total"] == 0
    assert client.get("/api/chat/sessions", headers=a).json()["total"] == 1


def test_delete_conversation(client, db):
    add_user(db)
    headers = login(client, "emp@example.com")
    sid = client.post("/api/chat", headers=headers, json={"question": "VPN fails"}).json()["session_id"]
    assert client.delete(f"/api/chat/sessions/{sid}", headers=headers).status_code == 204
    assert client.get(f"/api/chat/sessions/{sid}", headers=headers).status_code == 404
    assert db.chat_messages.count_documents({"session_id": sid}) == 0


def test_bad_session_id_is_404(client, db):
    add_user(db)
    headers = login(client, "emp@example.com")
    assert client.get("/api/chat/sessions/not-an-id", headers=headers).status_code == 404


def test_empty_question_is_rejected(client, db):
    add_user(db)
    assert client.post("/api/chat", headers=login(client, "emp@example.com"), json={"question": ""}).status_code == 422


class _Boom(FakeLLM):
    def __init__(self, exc):
        super().__init__()
        self.exc = exc

    def generate_structured(self, prompt, schema):
        raise self.exc


def _chat_with(make_client, db, service):
    add_user(db)
    with make_client(service) as client:
        return client.post("/api/chat", headers=login(client, "emp@example.com"), json={"question": "VPN fails"})


def test_gemini_busy_becomes_503(make_client, db):
    resp = _chat_with(make_client, db, make_service(_Boom(LLMBusyError("quota"))))
    assert resp.status_code == 503 and "busy" in resp.json()["detail"]


def test_unexpected_error_is_hidden(make_client, db):
    resp = _chat_with(make_client, db, make_service(_Boom(RuntimeError("secret internal detail"))))
    assert resp.status_code == 502 and "secret internal detail" not in resp.text


def test_chat_rate_limit_is_per_user(client, db, monkeypatch):
    monkeypatch.setattr(dependencies, "chat_limiter", dependencies.RateLimiter(2, "slow down"))
    add_user(db, email="a@example.com")
    add_user(db, email="b@example.com")
    a, b = login(client, "a@example.com"), login(client, "b@example.com")
    codes = [client.post("/api/chat", headers=a, json={"question": "hi"}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]
    assert client.post("/api/chat", headers=b, json={"question": "hi"}).status_code == 200


def test_not_ready_when_agent_failed(monkeypatch, db, settings, knowledge_base):
    import app.main as main

    def broken(_settings, _kb, _db):
        raise RuntimeError("GEMINI_API_KEY is not set.")

    monkeypatch.setattr(main, "create_chat_service", broken)
    with TestClient(create_app(settings=settings, db=db, knowledge_base=knowledge_base)) as client:
        ready = client.get("/ready")
    assert ready.status_code == 503
    assert ready.json()["checks"]["agent"] == "down" and "GEMINI_API_KEY" in ready.json()["errors"]["agent"]
