"""Document upload and ingestion, with fake Gemini embeddings and a fake Pinecone index."""

from io import BytesIO
from pathlib import Path

from app.agents.models import LLMBusyError
from app.ingestion.pipeline import recover_interrupted_jobs
from app.vectorstore.pinecone_client import PineconeRetriever
from tests.conftest import add_user, login, workspace

VPN_TEXT = ("VPN troubleshooting guide. If the VPN connects but internal sites do not load, "
            "flush the DNS cache and reconnect the VPN. ") * 6
LEAVE_TEXT = "Leave policy. Employees get 20 days of paid leave per year. Ask HR to approve leave. " * 5


def admin_headers(client, db):
    add_user(db, email="admin@example.com", role="ADMIN", name="Ada Admin")
    return login(client, "admin@example.com")


def upload(client, headers, *files):
    return client.post("/api/admin/documents", headers=headers,
                       files=[("files", (name, BytesIO(data), "application/octet-stream")) for name, data in files])


def test_employees_cannot_manage_documents(client, db):
    add_user(db)
    headers = login(client, "emp@example.com")
    assert upload(client, headers, ("a.txt", b"hello")).status_code == 403
    assert client.get("/api/admin/documents", headers=headers).status_code == 403
    assert client.get("/api/admin/ingestion-jobs", headers=headers).status_code == 403


def test_upload_indexes_the_document(client, db, knowledge_base):
    headers = admin_headers(client, db)
    resp = upload(client, headers, ("vpn-guide.txt", VPN_TEXT.encode()))
    assert resp.status_code == 200
    result = resp.json()[0]
    assert result["error"] is None and result["document"]["status"] == "UPLOADED"
    doc_id = result["document"]["id"]

    # The background job ran after the response.
    detail = client.get(f"/api/admin/documents/{doc_id}", headers=headers).json()
    assert detail["status"] == "INDEXED" and detail["indexed_version"] == 1
    assert detail["chunk_count"] > 1 and detail["uploaded_by"]["email"] == "admin@example.com"
    assert detail["jobs"][0]["status"] == "INDEXED" and len(detail["versions"]) == 1

    ids = knowledge_base.index.ids()
    assert len(ids) == detail["chunk_count"] and all(i.startswith(f"{doc_id}-v1-c") for i in ids)
    assert db.document_chunks.count_documents({"document_id": doc_id}) == detail["chunk_count"]
    actions = [a["action"] for a in db.audit_logs.find({"resource_id": doc_id})]
    assert "document.uploaded" in actions and "document.indexed" in actions

    dashboard = client.get("/api/admin/dashboard", headers=headers).json()
    assert dashboard["documents"]["indexed"] == 1 and dashboard["ingestion"]["succeeded"] == 1


def test_bad_and_duplicate_files_are_rejected(client, db):
    headers = admin_headers(client, db)
    first = upload(client, headers, ("guide.txt", VPN_TEXT.encode())).json()[0]
    assert first["error"] is None

    results = upload(client, headers,
                     ("tool.exe", b"MZ..."), ("fake.pdf", b"not a pdf"), ("copy.txt", VPN_TEXT.encode()),
                     ("empty.txt", b"")).json()
    errors = [r["error"] for r in results]
    assert "only PDF, DOCX and TXT" in errors[0]
    assert "not a valid PDF" in errors[1]
    assert "already uploaded as 'guide.txt'" in errors[2]
    assert "empty" in errors[3]
    assert client.get("/api/admin/documents", headers=headers).json()["total"] == 1


def test_filenames_cannot_escape_storage(client, db, settings):
    headers = admin_headers(client, db)
    result = upload(client, headers, ("../../evil.txt", LEAVE_TEXT.encode())).json()[0]
    assert result["document"]["original_filename"] == "evil.txt"
    stored = Path(db.documents.find_one()["storage_path"]).resolve()
    assert stored.is_relative_to(Path(settings.storage_dir).resolve()) and stored.name == "original.txt"


def test_docx_upload_is_indexed(client, db):
    from docx import Document

    buffer = BytesIO()
    document = Document()
    document.add_paragraph(LEAVE_TEXT)
    document.save(buffer)
    headers = admin_headers(client, db)
    doc = upload(client, headers, ("handbook.docx", buffer.getvalue())).json()[0]["document"]
    assert client.get(f"/api/admin/documents/{doc['id']}", headers=headers).json()["status"] == "INDEXED"


def test_search_only_returns_live_documents(client, db, knowledge_base):
    headers = admin_headers(client, db)
    doc_id = upload(client, headers, ("vpn-guide.txt", VPN_TEXT.encode())).json()[0]["document"]["id"]
    retriever = PineconeRetriever(knowledge_base, db, top_k=2)
    ws = workspace(db)
    namespace = f"documents-{ws}"

    found = retriever.search("vpn dns", ws)
    assert found and found[0].source == "vpn-guide" and "VPN" in found[0].content  # the name, or file name without .txt

    # A stray vector for a version that isn't live must never reach the agent.
    stray = knowledge_base.index.vectors[namespace][f"{doc_id}-v1-c00000"] | {"id": f"{doc_id}-v9-c00000"}
    stray = {**stray, "metadata": {**stray["metadata"], "document_version": 9, "text": "stale"}}
    knowledge_base.index.upsert([stray], namespace)
    assert all(c.content != "stale" for c in retriever.search("vpn", ws))

    assert client.delete(f"/api/admin/documents/{doc_id}", headers=headers).status_code == 204
    assert retriever.search("vpn dns", ws) == []


def test_replace_switches_to_the_new_version(client, db, knowledge_base):
    headers = admin_headers(client, db)
    doc_id = upload(client, headers, ("policy.txt", VPN_TEXT.encode())).json()[0]["document"]["id"]

    resp = client.post(f"/api/admin/documents/{doc_id}/replace", headers=headers,
                       files={"file": ("policy-2026.txt", BytesIO(LEAVE_TEXT.encode()), "text/plain")})
    assert resp.status_code == 200 and resp.json()["current_version"] == 2

    detail = client.get(f"/api/admin/documents/{doc_id}", headers=headers).json()
    assert detail["status"] == "INDEXED" and detail["indexed_version"] == 2
    assert detail["original_filename"] == "policy-2026.txt"
    assert [v["version_number"] for v in detail["versions"]] == [2, 1]
    assert all(i.startswith(f"{doc_id}-v2-") for i in knowledge_base.index.ids())  # old vectors removed
    assert db.document_chunks.count_documents({"document_id": doc_id, "version_number": 1}) == 0

    same = client.post(f"/api/admin/documents/{doc_id}/replace", headers=headers,
                       files={"file": ("again.txt", BytesIO(LEAVE_TEXT.encode()), "text/plain")})
    assert same.status_code == 409


def test_failed_ingestion_can_be_retried(client, db, knowledge_base):
    headers = admin_headers(client, db)
    knowledge_base.embedder.fail_with = LLMBusyError("busy")
    doc_id = upload(client, headers, ("vpn.txt", VPN_TEXT.encode())).json()[0]["document"]["id"]

    detail = client.get(f"/api/admin/documents/{doc_id}", headers=headers).json()
    assert detail["status"] == "FAILED" and detail["indexed_version"] is None
    assert "rate-limited" in detail["last_error"] and "rate-limited" in detail["jobs"][0]["error_message"]
    assert knowledge_base.index.ids() == []

    knowledge_base.embedder.fail_with = None
    resp = client.post(f"/api/admin/documents/{doc_id}/retry", headers=headers)
    assert resp.status_code == 200
    detail = client.get(f"/api/admin/documents/{doc_id}", headers=headers).json()
    assert detail["status"] == "INDEXED" and detail["jobs"][0]["retry_count"] == 1
    assert client.post(f"/api/admin/documents/{doc_id}/retry", headers=headers).status_code == 409

    jobs = client.get("/api/admin/ingestion-jobs", headers=headers).json()
    assert [j["status"] for j in jobs["items"]] == ["INDEXED", "FAILED"]


def test_delete_removes_everything(client, db, settings, knowledge_base):
    headers = admin_headers(client, db)
    doc_id = upload(client, headers, ("vpn.txt", VPN_TEXT.encode())).json()[0]["document"]["id"]
    folder = Path(settings.storage_dir) / doc_id
    assert folder.exists()

    assert client.delete(f"/api/admin/documents/{doc_id}", headers=headers).status_code == 204
    assert knowledge_base.index.ids() == [] and not folder.exists()
    for name in ("documents", "document_versions", "document_chunks", "ingestion_jobs"):
        assert db[name].count_documents({}) == 0
    assert db.audit_logs.find_one({"action": "document.deleted"})["metadata"]["filename"] == "vpn.txt"
    assert client.get(f"/api/admin/documents/{doc_id}", headers=headers).status_code == 404


def test_download_and_search_filters(client, db):
    headers = admin_headers(client, db)
    upload(client, headers, ("vpn.txt", VPN_TEXT.encode()), ("leave.txt", LEAVE_TEXT.encode()))
    page = client.get("/api/admin/documents?search=lea", headers=headers).json()
    assert page["total"] == 1 and page["items"][0]["original_filename"] == "leave.txt"
    assert client.get("/api/admin/documents?status=FAILED", headers=headers).json()["total"] == 0

    file = client.get(f"/api/admin/documents/{page['items'][0]['id']}/file", headers=headers)
    assert file.status_code == 200 and file.content == LEAVE_TEXT.encode()


def test_interrupted_jobs_are_marked_failed(db):
    db.documents.insert_one({"_id": __import__("bson").ObjectId("0123456789ab0123456789ab"), "status": "CHUNKING"})
    db.ingestion_jobs.insert_one({"document_id": "0123456789ab0123456789ab", "status": "CHUNKING"})
    assert recover_interrupted_jobs(db) == 1
    assert db.ingestion_jobs.find_one()["status"] == "FAILED"
    assert "restart" in db.documents.find_one()["last_error"]


def test_settings_page_shows_no_secrets(client, db):
    headers = admin_headers(client, db)
    body = client.get("/api/admin/settings", headers=headers).json()
    assert body["knowledge_base_ready"] is True and body["embedding_dimensions"] == 768
    assert not any("key" in k.lower() or "secret" in k.lower() for k in body)
