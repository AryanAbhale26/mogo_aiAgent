"""Documents have names the admin chooses, and chat users can pick which documents to search."""

from io import BytesIO

from app.services.chat_service import ChatService
from app.vectorstore.pinecone_client import PineconeRetriever
from tests.conftest import add_user, login, workspace
from tests.fakes import FakeLLM, FakeRetriever
from tests.test_documents import LEAVE_TEXT, VPN_TEXT


def upload(client, headers, files, titles=None):
    data = {"titles": titles} if titles is not None else None
    return client.post("/api/admin/documents", headers=headers, data=data,
                       files=[("files", (name, BytesIO(body), "text/plain")) for name, body in files])


def admin(client, db):
    add_user(db, email="admin@example.com", role="ADMIN")
    return login(client, "admin@example.com")


# --- names -------------------------------------------------------------------------------------

def test_admin_names_each_document_at_upload(client, db):
    headers = admin(client, db)
    results = upload(client, headers, [("vpn.txt", VPN_TEXT.encode()), ("leave.txt", LEAVE_TEXT.encode())],
                     titles=["  VPN   troubleshooting guide ", "Leave policy 2026"]).json()
    assert [r["document"]["title"] for r in results] == ["VPN troubleshooting guide", "Leave policy 2026"]
    listed = client.get("/api/admin/documents", headers=headers).json()["items"]
    assert {d["title"] for d in listed} == {"VPN troubleshooting guide", "Leave policy 2026"}


def test_without_a_name_the_file_name_is_used(client, db):
    result = upload(client, admin(client, db), [("it-handbook.txt", VPN_TEXT.encode())]).json()[0]
    assert result["document"]["title"] == "it-handbook"


def test_too_long_a_name_is_refused(client, db):
    result = upload(client, admin(client, db), [("a.txt", VPN_TEXT.encode())], titles=["x" * 121]).json()[0]
    assert result["document"] is None and "under 120" in result["error"]


def test_admin_can_rename_a_document(client, db):
    headers = admin(client, db)
    doc_id = upload(client, headers, [("vpn.txt", VPN_TEXT.encode())]).json()[0]["document"]["id"]
    resp = client.patch(f"/api/admin/documents/{doc_id}", headers=headers, json={"title": "VPN help"})
    assert resp.status_code == 200 and resp.json()["title"] == "VPN help"
    assert db.audit_logs.count_documents({"action": "document.renamed"}) == 1
    assert client.patch(f"/api/admin/documents/{doc_id}", headers=headers, json={"title": ""}).status_code == 422


def test_employees_cannot_rename(client, db):
    headers = admin(client, db)
    doc_id = upload(client, headers, [("vpn.txt", VPN_TEXT.encode())]).json()[0]["document"]["id"]
    add_user(db)
    emp = login(client, "emp@example.com")
    assert client.patch(f"/api/admin/documents/{doc_id}", headers=emp, json={"title": "x"}).status_code == 403


def test_answer_sources_show_the_document_name(client, db, knowledge_base):
    upload(client, admin(client, db), [("vpn.txt", VPN_TEXT.encode())], titles=["VPN troubleshooting guide"])
    found = PineconeRetriever(knowledge_base, db, top_k=2).search("vpn dns", workspace(db))
    assert found and found[0].source == "VPN troubleshooting guide"


# --- picking documents in the chat -------------------------------------------------------------

def test_chat_lists_searchable_documents_by_name_for_everyone_in_the_company(client, db):
    headers = admin(client, db)
    upload(client, headers, [("vpn.txt", VPN_TEXT.encode()), ("leave.txt", LEAVE_TEXT.encode())],
           titles=["VPN guide", "Leave policy"])
    add_user(db)
    docs = client.get("/api/chat/documents", headers=login(client, "emp@example.com")).json()
    assert [d["title"] for d in docs] == ["Leave policy", "VPN guide"]  # alphabetical


def test_search_only_uses_the_chosen_documents(client, db, knowledge_base):
    results = upload(client, admin(client, db), [("vpn.txt", VPN_TEXT.encode()), ("leave.txt", LEAVE_TEXT.encode())],
                     titles=["VPN guide", "Leave policy"]).json()
    vpn_id, leave_id = (r["document"]["id"] for r in results)
    retriever = PineconeRetriever(knowledge_base, db, top_k=10)
    ws = workspace(db)
    assert {c.source for c in retriever.search("vpn dns", ws)} == {"VPN guide", "Leave policy"}
    assert {c.source for c in retriever.search("vpn dns", ws, [leave_id])} == {"Leave policy"}
    assert {c.source for c in retriever.search("vpn dns", ws, [vpn_id, leave_id])} == {"VPN guide", "Leave policy"}


def test_unknown_or_other_company_documents_are_refused(client, db):
    headers = admin(client, db)
    add_user(db, email="other@example.com", role="ADMIN", ws="Globex")
    other = upload(client, login(client, "other@example.com"), [("x.txt", VPN_TEXT.encode())]).json()[0]
    for bad in (["000000000000000000000000"], [other["document"]["id"]]):
        resp = client.post("/api/chat", headers=headers, json={"question": "VPN?", "document_ids": bad})
        assert resp.status_code == 400 and "isn't available" in resp.json()["detail"]


def test_chosen_documents_reach_the_search_and_web_is_skipped(make_client, db):
    retriever = FakeRetriever(chunks=[])  # nothing found in the chosen document
    service = ChatService(FakeLLM(kb_grades=("weak", "weak")), retriever, _NoWeb(),
                          max_question_chars=2000, max_rewrites=1)
    with make_client(service) as client:
        headers = admin(client, db)
        doc_id = upload(client, headers, [("vpn.txt", VPN_TEXT.encode())]).json()[0]["document"]["id"]
        answer = client.post("/api/chat", headers=headers,
                             json={"question": "What is the VPN policy?", "document_ids": [doc_id]}).json()
    assert retriever.document_ids[0] == [doc_id]
    assert answer["source_used"] == "insufficient_evidence"
    assert "document(s) you picked don't seem to cover this" in answer["answer"]
    assert "on the web" not in answer["answer"]
    assert any(s["node"] == "search_web" and s["outcome"] == "skipped" for s in answer["trace"])


class _NoWeb:
    def search(self, query):
        raise AssertionError("web search must not run when documents are chosen")


def test_demo_only_lists_its_own_documents(client, db):
    headers = admin(client, db)
    upload(client, headers, [("vpn.txt", VPN_TEXT.encode())], titles=["Admin VPN guide"])
    add_user(db, email="demo@example.com", role="ADMIN")
    db.users.update_one({"email": "demo@example.com"}, {"$set": {"is_demo": True}})
    demo = login(client, "demo@example.com")
    upload(client, demo, [("leave.txt", LEAVE_TEXT.encode())], titles=["My leave notes"])
    assert [d["title"] for d in client.get("/api/chat/documents", headers=demo).json()] == ["My leave notes"]

