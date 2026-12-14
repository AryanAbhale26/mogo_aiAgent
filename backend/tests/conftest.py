import mongomock
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api import dependencies
from app.core.config import Settings
from app.database.indexes import ensure_indexes
from app.main import create_app
from app.services import user_service, workspace_service
from app.services.chat_service import ChatService
from app.vectorstore.pinecone_client import KnowledgeBase
from tests.fakes import FakeEmbedder, FakeIndex, FakeLLM, FakeMailer, FakeRetriever, FakeWeb

PASSWORD = "correct-horse-battery"


@pytest.fixture
def settings(tmp_path):
    return Settings(_env_file=None, jwt_secret_key=SecretStr("test-secret-key-that-is-long-enough-123"),
                    storage_dir=tmp_path / "documents", chunk_size=200, chunk_overlap=20)


@pytest.fixture
def knowledge_base():
    return KnowledgeBase(FakeEmbedder(), FakeIndex(), "documents")


@pytest.fixture
def db():
    database = mongomock.MongoClient(tz_aware=True)["mogo_test"]
    ensure_indexes(database)
    return database


@pytest.fixture(autouse=True)
def fresh_limiters(monkeypatch):
    monkeypatch.setattr(dependencies, "chat_limiter", dependencies.RateLimiter(100, "slow down"))
    monkeypatch.setattr(dependencies, "login_limiter", dependencies.RateLimiter(100, "slow down"))
    monkeypatch.setattr(dependencies, "password_reset_limiter", dependencies.RateLimiter(100, "slow down"))


@pytest.fixture
def mailer():
    return FakeMailer()


def make_service(llm=None):
    return ChatService(llm or FakeLLM(), FakeRetriever(), FakeWeb(), max_question_chars=2000, max_rewrites=1)


@pytest.fixture
def make_client(db, settings, knowledge_base, mailer):
    def _make(service=None):
        return TestClient(create_app(chat_service=service or make_service(), settings=settings, db=db,
                                     knowledge_base=knowledge_base, mailer=mailer))
    return _make


@pytest.fixture
def client(make_client):
    with make_client() as c:
        yield c


def workspace(db, name="Acme"):
    """The id of the workspace with this name (created on first use)."""
    found = db.workspaces.find_one({"slug": workspace_service.slugify(name)})
    return str((found or workspace_service.create(db, name))["_id"])


def add_user(db, email="emp@example.com", role="EMPLOYEE", name="Test User", active=True, ws="Acme"):
    """A company user; role="SUPERADMIN" makes Mogo's operator, who belongs to no company."""
    wid = None if role == "SUPERADMIN" else workspace(db, ws)
    user = user_service.create_user(db, name=name, email=email, password=PASSWORD, role=role, workspace_id=wid)
    if not active:
        db.users.update_one({"_id": user["_id"]}, {"$set": {"is_active": False}})
    return user


def login(client, email):
    resp = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}
