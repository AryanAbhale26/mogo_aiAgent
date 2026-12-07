"""Each company only ever sees its own users, documents, logs and search results."""

from io import BytesIO

import mongomock

from app.database.indexes import ensure_indexes
from app.services import workspace_service
from app.services.chat_service import ChatService
from app.vectorstore.pinecone_client import PineconeRetriever
from tests.conftest import PASSWORD, add_user, login, workspace
from tests.fakes import FakeLLM, FakeRetriever, FakeWeb

VPN_TEXT = b"VPN guide. If the VPN connects but sites do not load, flush the DNS cache. " * 8


def upload(client, headers, name, data):
    return client.post("/api/admin/documents", headers=headers,
                       files=[("files", (name, BytesIO(data), "text/plain"))])


def two_companies(client, db):
    add_user(db, email="a@acme.com", role="ADMIN", ws="Acme")
    add_user(db, email="emp@acme.com", ws="Acme")
    add_user(db, email="b@globex.com", role="ADMIN", ws="Globex")
    return login(client, "a@acme.com"), login(client, "b@globex.com")


def test_admins_only_see_their_own_company(client, db, knowledge_base):
    acme, globex = two_companies(client, db)
    doc = upload(client, acme, "vpn.txt", VPN_TEXT).json()[0]["document"]

    assert client.get("/api/admin/documents", headers=globex).json()["total"] == 0
    assert client.get(f"/api/admin/documents/{doc['id']}", headers=globex).status_code == 404
    assert client.delete(f"/api/admin/documents/{doc['id']}", headers=globex).status_code == 404
    assert client.get("/api/admin/ingestion-jobs", headers=globex).json()["total"] == 0
    assert client.get("/api/admin/dashboard", headers=globex).json()["documents"]["total"] == 0

    globex_users = client.get("/api/admin/users", headers=globex).json()["items"]
    assert [u["email"] for u in globex_users] == ["b@globex.com"]
    acme_emp = next(u for u in client.get("/api/admin/users", headers=acme).json()["items"]
                    if u["email"] == "emp@acme.com")
    assert client.get(f"/api/admin/users/{acme_emp['id']}", headers=globex).status_code == 404
    assert client.patch(f"/api/admin/users/{acme_emp['id']}", headers=globex,
                        json={"is_active": False}).status_code == 404

    logs = client.get("/api/admin/audit-logs?page_size=100", headers=globex).json()["items"]
    assert all(entry.get("actor_email") != "a@acme.com" for entry in logs)

    # The same file can be uploaded by both companies; it isn't a "duplicate" across companies.
    assert upload(client, globex, "vpn.txt", VPN_TEXT).json()[0]["error"] is None


def test_search_never_crosses_companies(client, db, knowledge_base):
    acme, _ = two_companies(client, db)
    upload(client, acme, "vpn.txt", VPN_TEXT)
    retriever = PineconeRetriever(knowledge_base, db, top_k=3)
    assert retriever.search("vpn dns", workspace(db, "Acme"))
    assert retriever.search("vpn dns", workspace(db, "Globex")) == []
    assert retriever.search("vpn dns", "") == []


def test_chat_searches_the_askers_workspace(make_client, db):
    retriever = FakeRetriever()
    service = ChatService(FakeLLM(), retriever, FakeWeb(), max_question_chars=2000, max_rewrites=1)
    add_user(db, email="emp@acme.com", ws="Acme")
    with make_client(service) as client:
        headers = login(client, "emp@acme.com")
        resp = client.post("/api/chat", headers=headers, json={"question": "How do I fix the VPN?"})
    assert resp.status_code == 200, resp.text
    assert retriever.workspaces and set(retriever.workspaces) == {workspace(db, "Acme")}


def test_me_shows_the_workspace(client, db):
    add_user(db, email="emp@acme.com", ws="Acme")
    me = client.get("/api/auth/me", headers=login(client, "emp@acme.com")).json()
    assert me["workspace_name"] == "Acme" and me["is_platform_owner"] is False


def test_platform_routes_are_owner_only(client, db):
    acme, _ = two_companies(client, db)
    assert client.get("/api/platform/workspaces", headers=acme).status_code == 403
    add_user(db, email="owner@mogo.app", role="ADMIN", ws="Mogo", owner=True)
    owner = login(client, "owner@mogo.app")
    names = [w["name"] for w in client.get("/api/platform/workspaces", headers=owner).json()]
    assert names == ["Acme", "Globex", "Mogo"]


def test_owner_creates_a_company_with_its_first_admin(client, db):
    add_user(db, email="owner@mogo.app", role="ADMIN", ws="Mogo", owner=True)
    owner = login(client, "owner@mogo.app")
    body = {"name": "Initech", "admin_name": "Ian", "admin_email": "ian@initech.com", "admin_password": PASSWORD}
    resp = client.post("/api/platform/workspaces", headers=owner, json=body)
    assert resp.status_code == 201, resp.text
    assert resp.json()["admin_count"] == 1 and resp.json()["slug"] == "initech"
    assert client.post("/api/platform/workspaces", headers=owner, json=body).status_code == 409  # email taken
    again = body | {"admin_email": "other@initech.com"}
    assert client.post("/api/platform/workspaces", headers=owner, json=again).status_code == 409  # name taken

    me = client.get("/api/auth/me", headers=login(client, "ian@initech.com")).json()
    assert me["workspace_name"] == "Initech" and me["role"] == "ADMIN"


def test_suspending_a_company_locks_it_out(client, db):
    acme, _ = two_companies(client, db)
    add_user(db, email="owner@mogo.app", role="ADMIN", ws="Mogo", owner=True)
    owner = login(client, "owner@mogo.app")
    acme_id = workspace(db, "Acme")

    resp = client.patch(f"/api/platform/workspaces/{acme_id}", headers=owner, json={"is_active": False})
    assert resp.status_code == 200 and resp.json()["is_active"] is False
    assert client.get("/api/admin/documents", headers=acme).status_code == 401  # old token stops working
    locked = client.post("/api/auth/login", json={"email": "a@acme.com", "password": PASSWORD})
    assert locked.status_code == 401 and "suspended" in locked.json()["detail"]
    acme_ids = [str(u["_id"]) for u in db.users.find({"workspace_id": acme_id})]
    assert db.refresh_tokens.count_documents({"user_id": {"$in": acme_ids}}) == 0  # every session ended

    own = workspace(db, "Mogo")
    assert client.patch(f"/api/platform/workspaces/{own}", headers=owner, json={"is_active": False}).status_code == 403

    client.patch(f"/api/platform/workspaces/{acme_id}", headers=owner, json={"is_active": True})
    assert client.post("/api/auth/login", json={"email": "a@acme.com", "password": PASSWORD}).status_code == 200


def test_old_data_moves_into_a_workspace_once():
    db = mongomock.MongoClient(tz_aware=True)["mogo_migrate"]
    ensure_indexes(db)
    db.users.insert_many([{"email": "first@x.com", "role": "ADMIN", "is_active": True, "created_at": 1},
                          {"email": "second@x.com", "role": "ADMIN", "is_active": True, "created_at": 2}])
    db.documents.insert_one({"original_filename": "old.pdf"})

    wid = workspace_service.migrate_to_workspaces(db, "Mogo")
    assert wid and db.documents.find_one()["workspace_id"] == wid
    assert db.users.count_documents({"workspace_id": wid}) == 2
    assert db.users.find_one({"email": "first@x.com"})["is_platform_owner"] is True
    assert db.users.find_one({"email": "second@x.com"}).get("is_platform_owner") is None
    assert workspace_service.migrate_to_workspaces(db, "Mogo") is None  # nothing left to move
