"""Documents: upload, replace, retry, delete and list. Processing itself happens in app.ingestion.pipeline."""

import re
from pathlib import Path

from bson import ObjectId
from pymongo.database import Database

from app.core.config import Settings
from app.database.mongodb import as_utc, utcnow
from app.ingestion.files import CheckedFile, delete_document_files, save_version
from app.ingestion.pipeline import ACTIVE_STATES
from app.schemas.documents import DocumentDetail, DocumentOut, JobOut, UserRef, VersionOut
from app.services import audit_service
from app.vectorstore.pinecone_client import KnowledgeBase


class DocumentError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _users(db: Database, ids: set[str]) -> dict[str, UserRef]:
    valid = [ObjectId(i) for i in ids if i and ObjectId.is_valid(i)]
    found = {str(u["_id"]): UserRef(id=str(u["_id"]), name=u["name"], email=u["email"])
             for u in db.users.find({"_id": {"$in": valid}}, {"name": 1, "email": 1})}
    return {i: found.get(i, UserRef(id=i)) for i in ids}


MAX_TITLE_CHARS = 120


def title_of(doc: dict) -> str:
    """The document's name; older documents without one use their file name without the extension."""
    return doc.get("title") or Path(doc["original_filename"]).stem or doc["original_filename"]


def clean_title(title: str | None, filename: str) -> str:
    title = " ".join((title or "").split())  # no leading/trailing or doubled spaces
    if len(title) > MAX_TITLE_CHARS:
        raise DocumentError(f"Keep the document name under {MAX_TITLE_CHARS} characters.")
    return title or Path(filename).stem or filename


def _doc_out(doc: dict, users: dict[str, UserRef]) -> DocumentOut:
    return DocumentOut(
        id=str(doc["_id"]), title=title_of(doc), original_filename=doc["original_filename"], mime_type=doc["mime_type"],
        file_size=doc["file_size"], checksum=doc["checksum"], status=doc["status"],
        current_version=doc["current_version"], indexed_version=doc.get("indexed_version"),
        chunk_count=doc.get("chunk_count"), page_count=doc.get("page_count"), last_error=doc.get("last_error"),
        uploaded_by=users.get(doc["uploaded_by"], UserRef(id=doc["uploaded_by"])),
        created_at=as_utc(doc["created_at"]), updated_at=as_utc(doc["updated_at"]),
    )


def job_out(job: dict, filename: str) -> JobOut:
    return JobOut(
        id=str(job["_id"]), document_id=job["document_id"], original_filename=filename,
        version_number=job["version_number"], status=job["status"], retry_count=job.get("retry_count", 0),
        error_message=job.get("error_message"), chunk_count=job.get("chunk_count"),
        created_at=as_utc(job["created_at"]),
        started_at=as_utc(job["started_at"]) if job.get("started_at") else None,
        completed_at=as_utc(job["completed_at"]) if job.get("completed_at") else None,
    )


def uploader_of(db: Database, workspace_id: str, document_id: str) -> str:
    """Who uploaded this document (raises "not found" for other companies' documents)."""
    return _get(db, workspace_id, document_id)["uploaded_by"]


def _get(db: Database, workspace_id: str, document_id: str) -> dict:
    """A document only if it belongs to this workspace (others look like "not found")."""
    doc = (db.documents.find_one({"_id": ObjectId(document_id), "workspace_id": workspace_id})
           if ObjectId.is_valid(document_id) else None)
    if doc is None:
        raise DocumentError("Document not found.", 404)
    return doc


def _check_duplicate(db: Database, workspace_id: str, checksum: str, filename: str) -> None:
    existing = db.documents.find_one({"workspace_id": workspace_id, "checksum": checksum,
                                      "status": {"$ne": "DELETING"}}, {"original_filename": 1})
    if existing is not None:
        raise DocumentError(f"{filename}: the same file is already uploaded as '{existing['original_filename']}'.", 409)


def _new_job(db: Database, workspace_id: str, document_id: str, version: int, status: str,
             retry_count: int = 0) -> str:
    now = utcnow()
    result = db.ingestion_jobs.insert_one({
        "workspace_id": workspace_id, "document_id": document_id, "version_number": version, "status": status,
        "retry_count": retry_count,
        "error_message": None, "created_at": now, "updated_at": now, "started_at": None, "completed_at": None,
    })
    return str(result.inserted_id)


def _add_version(db: Database, settings: Settings, workspace_id: str, document_id: str, version: int,
                 file: CheckedFile, actor_id: str) -> Path:
    path = save_version(Path(settings.storage_dir), document_id, version, file)
    db.document_versions.insert_one({
        "workspace_id": workspace_id, "document_id": document_id, "version_number": version,
        "storage_path": str(path),
        "original_filename": file.original_filename, "file_size": file.size, "checksum": file.checksum,
        "created_at": utcnow(), "created_by": actor_id,
    })
    return path


def upload(db: Database, settings: Settings, file: CheckedFile, actor: dict,
           title: str | None = None) -> tuple[DocumentOut, str]:
    """Stores the file and creates its records. Returns (document, job id to process)."""
    ws = actor["workspace_id"]
    title = clean_title(title, file.original_filename)
    _check_duplicate(db, ws, file.checksum, file.original_filename)
    actor_id = str(actor["_id"])
    oid = ObjectId()
    document_id = str(oid)
    path = _add_version(db, settings, ws, document_id, 1, file, actor_id)
    now = utcnow()
    doc = {
        "_id": oid, "workspace_id": ws, "title": title, "filename": path.name,
        "original_filename": file.original_filename,
        "storage_path": str(path),
        "mime_type": file.mime_type, "file_size": file.size, "checksum": file.checksum, "uploaded_by": actor_id,
        "current_version": 1, "indexed_version": None, "status": "UPLOADED", "last_error": None,
        "created_at": now, "updated_at": now,
    }
    db.documents.insert_one(doc)
    job_id = _new_job(db, ws, document_id, 1, "UPLOADED")
    audit_service.record(db, action="document.uploaded", resource_type="document", resource_id=document_id,
                         actor_id=actor_id, actor_email=actor["email"], workspace_id=ws,
                         metadata={"filename": file.original_filename, "title": title, "size": file.size})
    return _doc_out(doc, _users(db, {actor_id})), job_id


def rename(db: Database, document_id: str, title: str, actor: dict) -> DocumentOut:
    ws = actor["workspace_id"]
    doc = _get(db, ws, document_id)
    new_title = clean_title(title, doc["original_filename"])
    old_title = title_of(doc)
    db.documents.update_one({"_id": doc["_id"]}, {"$set": {"title": new_title, "updated_at": utcnow()}})
    audit_service.record(db, action="document.renamed", resource_type="document", resource_id=document_id,
                         actor_id=str(actor["_id"]), actor_email=actor["email"], workspace_id=ws,
                         metadata={"from": old_title, "to": new_title})
    doc.update(title=new_title)
    return _doc_out(doc, _users(db, {doc["uploaded_by"]}))


def chat_documents(db: Database, workspace_id: str, uploaded_by: str | None = None) -> list[dict]:
    """Searchable (indexed) documents, by name, for the chat's document picker."""
    query: dict = {"workspace_id": workspace_id, "indexed_version": {"$ne": None}, "status": {"$ne": "DELETING"}}
    if uploaded_by is not None:
        query["uploaded_by"] = uploaded_by
    docs = db.documents.find(query, {"title": 1, "original_filename": 1})
    return sorted(({"id": str(d["_id"]), "title": title_of(d)} for d in docs), key=lambda d: d["title"].lower())


def replace(db: Database, settings: Settings, document_id: str, file: CheckedFile,
            actor: dict) -> tuple[DocumentOut, str]:
    ws = actor["workspace_id"]
    doc = _get(db, ws, document_id)
    if doc["status"] in ACTIVE_STATES or doc["status"] == "DELETING":
        raise DocumentError("This document is still being processed. Wait until it finishes.", 409)
    if file.checksum == doc["checksum"]:
        raise DocumentError("This is the same file as the current version.", 409)
    _check_duplicate(db, ws, file.checksum, file.original_filename)

    actor_id = str(actor["_id"])
    version = doc["current_version"] + 1
    path = _add_version(db, settings, ws, document_id, version, file, actor_id)
    updates = {
        "filename": path.name, "original_filename": file.original_filename, "storage_path": str(path),
        "mime_type": file.mime_type, "file_size": file.size, "checksum": file.checksum,
        "current_version": version, "status": "UPLOADED", "last_error": None, "updated_at": utcnow(),
    }
    db.documents.update_one({"_id": doc["_id"]}, {"$set": updates})
    job_id = _new_job(db, ws, document_id, version, "UPLOADED")
    audit_service.record(db, action="document.replaced", resource_type="document", resource_id=document_id,
                         actor_id=actor_id, actor_email=actor["email"], workspace_id=ws,
                         metadata={"filename": file.original_filename, "version": version,
                                   "previous_filename": doc["original_filename"]})
    doc.update(updates)
    return _doc_out(doc, _users(db, {doc["uploaded_by"]})), job_id


def retry(db: Database, document_id: str, actor: dict) -> tuple[DocumentOut, str]:
    ws = actor["workspace_id"]
    doc = _get(db, ws, document_id)
    if doc["status"] != "FAILED":
        raise DocumentError("Only failed documents can be retried.", 409)
    last = db.ingestion_jobs.find_one({"document_id": document_id}, sort=[("created_at", -1)])
    retries = (last or {}).get("retry_count", 0) + 1
    job_id = _new_job(db, ws, document_id, doc["current_version"], "RETRYING", retry_count=retries)
    db.documents.update_one({"_id": doc["_id"]}, {"$set": {"status": "RETRYING", "updated_at": utcnow()}})
    audit_service.record(db, action="document.retried", resource_type="document", resource_id=document_id,
                         actor_id=str(actor["_id"]), actor_email=actor["email"], workspace_id=ws,
                         metadata={"version": doc["current_version"], "retry_count": retries})
    doc["status"] = "RETRYING"
    return _doc_out(doc, _users(db, {doc["uploaded_by"]})), job_id


def delete(db: Database, settings: Settings, kb: KnowledgeBase, document_id: str, actor: dict) -> None:
    ws = actor["workspace_id"]
    doc = _get(db, ws, document_id)
    if doc["status"] in ACTIVE_STATES:
        raise DocumentError("This document is still being processed. Wait until it finishes.", 409)
    db.documents.update_one({"_id": doc["_id"]}, {"$set": {"status": "DELETING", "updated_at": utcnow()}})
    try:
        kb.delete_prefix(f"{document_id}-", ws)  # every version's vectors
    except Exception:
        # Search ignores documents marked DELETING, so nothing leaks; the admin can try again.
        db.documents.update_one({"_id": doc["_id"]}, {"$set": {"status": "FAILED", "updated_at": utcnow(),
                                 "last_error": "Deleting from Pinecone failed. Try deleting again."}})
        raise DocumentError("Couldn't remove the document from Pinecone. Try again.", 502) from None
    delete_document_files(Path(settings.storage_dir), document_id)
    for collection in (db.document_chunks, db.document_versions, db.ingestion_jobs):
        collection.delete_many({"document_id": document_id})
    db.documents.delete_one({"_id": doc["_id"]})
    audit_service.record(db, action="document.deleted", resource_type="document", resource_id=document_id,
                         actor_id=str(actor["_id"]), actor_email=actor["email"], workspace_id=ws,
                         metadata={"filename": doc["original_filename"], "versions": doc["current_version"]})


def list_documents(db: Database, *, workspace_id: str, page: int, page_size: int, search: str | None = None,
                   status: str | None = None, uploaded_by: str | None = None) -> tuple[list[DocumentOut], int]:
    query: dict = {"workspace_id": workspace_id}
    if uploaded_by is not None:
        query["uploaded_by"] = uploaded_by
    if search:
        query["original_filename"] = {"$regex": re.escape(search.strip()), "$options": "i"}
    if status:
        query["status"] = status
    total = db.documents.count_documents(query)
    docs = list(db.documents.find(query).sort("created_at", -1).skip((page - 1) * page_size).limit(page_size))
    users = _users(db, {d["uploaded_by"] for d in docs})
    return [_doc_out(d, users) for d in docs], total


def get_detail(db: Database, workspace_id: str, document_id: str) -> DocumentDetail:
    doc = _get(db, workspace_id, document_id)
    versions = list(db.document_versions.find({"document_id": document_id}).sort("version_number", -1))
    jobs = list(db.ingestion_jobs.find({"document_id": document_id}).sort("created_at", -1).limit(20))
    users = _users(db, {doc["uploaded_by"], *(v["created_by"] for v in versions)})
    return DocumentDetail(
        **_doc_out(doc, users).model_dump(),
        versions=[VersionOut(version_number=v["version_number"], original_filename=v["original_filename"],
                             file_size=v["file_size"], checksum=v["checksum"], created_at=as_utc(v["created_at"]),
                             created_by=users[v["created_by"]]) for v in versions],
        jobs=[job_out(j, doc["original_filename"]) for j in jobs],
    )


def stored_file(db: Database, workspace_id: str, document_id: str) -> tuple[Path, str, str]:
    doc = _get(db, workspace_id, document_id)
    path = Path(doc["storage_path"])
    if not path.is_file():
        raise DocumentError("The stored file is missing.", 404)
    return path, doc["original_filename"], doc["mime_type"]


def list_jobs(db: Database, *, workspace_id: str, page: int, page_size: int,
              status: str | None = None, uploaded_by: str | None = None) -> tuple[list[JobOut], int]:
    query: dict = {"workspace_id": workspace_id}
    if uploaded_by is not None:
        own = [str(d["_id"]) for d in db.documents.find({"workspace_id": workspace_id, "uploaded_by": uploaded_by},
                                                        {"_id": 1})]
        query["document_id"] = {"$in": own}
    if status:
        query["status"] = status
    total = db.ingestion_jobs.count_documents(query)
    jobs = list(db.ingestion_jobs.find(query).sort("created_at", -1).skip((page - 1) * page_size).limit(page_size))
    ids = [ObjectId(j["document_id"]) for j in jobs if ObjectId.is_valid(j["document_id"])]
    names = {str(d["_id"]): d["original_filename"] for d in db.documents.find({"_id": {"$in": ids}},
                                                                           {"original_filename": 1})}
    return [job_out(j, names.get(j["document_id"], "(deleted)")) for j in jobs], total
