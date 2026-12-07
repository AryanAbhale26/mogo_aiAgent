import pytest
from fastapi.testclient import TestClient

from app.agents.models import LLMBusyError
from app.api import dependencies
from app.core.config import Settings
from app.main import create_app
from app.services.chat_service import ChatService
from tests.fakes import FakeLLM, FakeRetriever, FakeWeb

SETTINGS = Settings(_env_file=None)


@pytest.fixture(autouse=True)
def fresh_rate_limiter(monkeypatch):
    monkeypatch.setattr(dependencies, "_limiter", dependencies.RateLimiter(per_minute=100))


def client_with(service):
    return TestClient(create_app(chat_service=service, settings=SETTINGS))


def service(llm=None):
    return ChatService(llm or FakeLLM(), FakeRetriever(), FakeWeb(), max_question_chars=2000, max_rewrites=1)


def test_health_and_ready():
    with client_with(service()) as client:
        assert client.get("/health").json() == {"status": "ok"}
        assert client.get("/ready").status_code == 200


def test_chat_returns_answer_citations_and_trace():
    with client_with(service()) as client:
        resp = client.post("/api/chat", json={"question": "VPN fails"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["source_used"] == "private_kb"
    assert body["citations"][0]["title"] == "it-policy.pdf"
    assert body["trace"][0] == {"node": "input_guard", "outcome": "ok", "detail": ""}


def test_empty_question_is_rejected():
    with client_with(service()) as client:
        assert client.post("/api/chat", json={"question": ""}).status_code == 422


class _Boom(FakeLLM):
    def __init__(self, exc):
        super().__init__()
        self.exc = exc

    def generate_structured(self, prompt, schema):
        raise self.exc


def test_gemini_rate_limit_becomes_503():
    with client_with(service(_Boom(LLMBusyError("quota")))) as client:
        resp = client.post("/api/chat", json={"question": "VPN fails"})
    assert resp.status_code == 503 and "busy" in resp.json()["detail"]


def test_unexpected_error_is_hidden():
    with client_with(service(_Boom(RuntimeError("secret internal detail")))) as client:
        resp = client.post("/api/chat", json={"question": "VPN fails"})
    assert resp.status_code == 502
    assert "secret internal detail" not in resp.text


def test_rate_limit_per_client(monkeypatch):
    monkeypatch.setattr(dependencies, "_limiter", dependencies.RateLimiter(per_minute=2))
    with client_with(service(FakeLLM(route="direct"))) as client:
        codes = [client.post("/api/chat", json={"question": "hi"}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_not_ready_when_startup_failed(monkeypatch):
    import app.main as main

    def broken(_settings):
        raise RuntimeError("GEMINI_API_KEY is not set.")

    monkeypatch.setattr(main, "create_chat_service", broken)
    with TestClient(create_app(settings=SETTINGS)) as client:
        ready = client.get("/ready")
        chat = client.post("/api/chat", json={"question": "hi"})
    assert ready.status_code == 503 and "GEMINI_API_KEY" in ready.json()["reason"]
    assert chat.status_code == 503
