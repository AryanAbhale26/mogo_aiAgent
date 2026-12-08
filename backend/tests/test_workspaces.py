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
    assert me["workspace_name"] == "Acme" and me["role"] == "EMPLOYEE"


def test_platform_routes_are_owner_only(client, db):
    acme, _ = two_companies(client, db)
    assert client.get("/api/platform/workspaces", headers=acme).status_code == 403
    add_user(db, email="root@mogo.app", role="SUPERADMIN")
    owner = login(client, "root@mogo.app")
    names = [w["name"] for w in client.get("/api/platform/workspaces", headers=owner).json()]
    assert names == ["Acme", "Globex"]  # the super admin belongs to no company


def test_owner_creates_a_company_with_its_first_admin(client, db):
    add_user(db, email="root@mogo.app", role="SUPERADMIN")
    owner = login(client, "root@mogo.app")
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
    add_user(db, email="root@mogo.app", role="SUPERADMIN")
    owner = login(client, "root@mogo.app")
    acme_id = workspace(db, "Acme")

    resp = client.patch(f"/api/platform/workspaces/{acme_id}", headers=owner, json={"is_active": False})
    assert resp.status_code == 200 and resp.json()["is_active"] is False
    assert client.get("/api/admin/documents", headers=acme).status_code == 401  # old token stops working
    locked = client.post("/api/auth/login", json={"email": "a@acme.com", "password": PASSWORD})
    assert locked.status_code == 401 and "suspended" in locked.json()["detail"]
    acme_ids = [str(u["_id"]) for u in db.users.find({"workspace_id": acme_id})]
    assert db.refresh_tokens.count_documents({"user_id": {"$in": acme_ids}}) == 0  # every session ended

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
    assert db.users.count_documents({"workspace_id": wid, "role": "ADMIN"}) == 2
    assert workspace_service.migrate_to_workspaces(db, "Mogo") is None  # nothing left to move


def test_old_owner_flag_becomes_the_superadmin():
    db = mongomock.MongoClient(tz_aware=True)["mogo_migrate"]
    db.users.insert_one({"email": "root@x.com", "role": "ADMIN", "workspace_id": "w1", "is_platform_owner": True})
    db.refresh_tokens.insert_one({"user_id": str(db.users.find_one()["_id"])})
    assert workspace_service.migrate_platform_owner(db) == 1
    root = db.users.find_one()
    assert root["role"] == "SUPERADMIN" and root["workspace_id"] is None and "is_platform_owner" not in root
    assert db.refresh_tokens.count_documents({}) == 0
    assert workspace_service.migrate_platform_owner(db) == 0


def test_three_kinds_of_user_stay_apart(client, db):
    """Super admin: every company. Company admin: own company only, no companies. Employee: chat only."""
    acme, _ = two_companies(client, db)
    add_user(db, email="root@mogo.app", role="SUPERADMIN")
    root = login(client, "root@mogo.app")
    employee = login(client, "emp@acme.com")

    me = client.get("/api/auth/me", headers=root).json()
    assert me["role"] == "SUPERADMIN" and me["workspace_id"] is None
    for path in ("/api/admin/documents", "/api/admin/users", "/api/chat/sessions"):
        resp = client.get(path, headers=root)
        assert resp.status_code == 400 and "Choose a company" in resp.json()["detail"], path

    for headers in (acme, employee):
        assert client.get("/api/platform/workspaces", headers=headers).status_code == 403
        assert client.post("/api/platform/workspaces", headers=headers, json={}).status_code in (403, 422)
    assert client.get("/api/admin/users", headers=employee).status_code == 403

    # The header only works for the super admin: a company admin can't use it to peek at another company.
    globex_id = workspace(db, "Globex")
    users = client.get("/api/admin/users", headers=acme | {"X-Workspace-Id": globex_id}).json()["items"]
    assert {u["email"] for u in users} == {"a@acme.com", "emp@acme.com"}

    # A company admin can't make anyone a super admin.
    body = {"name": "X", "email": "x@acme.com", "password": PASSWORD, "role": "SUPERADMIN"}
    assert client.post("/api/admin/users", headers=acme, json=body).status_code == 422


def test_superadmin_adds_more_admins_to_a_company(client, db):
    two_companies(client, db)
    add_user(db, email="root@mogo.app", role="SUPERADMIN")
    root = login(client, "root@mogo.app")
    acme_id = workspace(db, "Acme")

    body = {"name": "Second", "email": "second@acme.com", "password": PASSWORD}
    resp = client.post(f"/api/platform/workspaces/{acme_id}/admins", headers=root, json=body)
    assert resp.status_code == 201 and resp.json()["workspace_name"] == "Acme" and resp.json()["role"] == "ADMIN"
    assert client.post(f"/api/platform/workspaces/{acme_id}/admins", headers=root, json=body).status_code == 409
    admins = client.get(f"/api/platform/workspaces/{acme_id}/admins", headers=root).json()
    assert [a["email"] for a in admins] == ["a@acme.com", "second@acme.com"]  # employees aren't listed
    assert client.get("/api/platform/workspaces/0123456789ab0123456789ab/admins", headers=root).status_code == 404


def test_superadmin_works_inside_any_company(client, db, knowledge_base):
    acme, _ = two_companies(client, db)
    add_user(db, email="root@mogo.app", role="SUPERADMIN")
    root = login(client, "root@mogo.app")
    in_acme = root | {"X-Workspace-Id": workspace(db, "Acme")}
    in_globex = root | {"X-Workspace-Id": workspace(db, "Globex")}

    # Full admin powers inside the chosen company.
    doc = upload(client, in_acme, "vpn.txt", VPN_TEXT).json()[0]["document"]
    assert client.get("/api/admin/documents", headers=acme).json()["total"] == 1  # the company sees it too
    assert {u["email"] for u in client.get("/api/admin/users", headers=in_acme).json()["items"]} == {
        "a@acme.com", "emp@acme.com"}
    body = {"name": "New", "email": "new@acme.com", "password": PASSWORD, "role": "EMPLOYEE"}
    assert client.post("/api/admin/users", headers=in_acme, json=body).json()["workspace_id"] == workspace(db, "Acme")
    assert client.get("/api/admin/dashboard", headers=in_acme).json()["documents"]["total"] == 1
    assert client.get("/api/admin/documents", headers=in_globex).json()["total"] == 0  # and only that company
    assert client.get(f"/api/admin/documents/{doc['id']}", headers=in_globex).status_code == 404

    # Chat with that company's documents; conversations are kept per company.
    assert client.post("/api/chat", headers=in_acme, json={"question": "VPN help"}).status_code == 200
    assert client.get("/api/chat/sessions", headers=in_acme).json()["total"] == 1
    assert client.get("/api/chat/sessions", headers=in_globex).json()["total"] == 0

    # What the super admin did is in the company's own audit log.
    logs = client.get("/api/admin/audit-logs?page_size=100", headers=acme).json()["items"]
    assert any(e["actor_email"] == "root@mogo.app" and e["action"] == "document.uploaded" for e in logs)
    bad = root | {"X-Workspace-Id": "0123456789ab0123456789ab"}
    assert client.get("/api/admin/documents", headers=bad).status_code == 404


def test_old_conversations_get_their_owners_company():
    db = mongomock.MongoClient(tz_aware=True)["mogo_migrate"]
    uid = db.users.insert_one({"email": "e@x.com", "workspace_id": "w1"}).inserted_id
    db.chat_sessions.insert_one({"user_id": str(uid), "title": "old"})
    assert workspace_service.migrate_chat_sessions(db) == 1
    assert db.chat_sessions.find_one()["workspace_id"] == "w1"
    assert workspace_service.migrate_chat_sessions(db) == 0
