"""The ingestion pipeline: one job takes one document version from UPLOADED to INDEXED (or FAILED).

Safe to re-run: vector ids are stable, so a retry overwrites what a failed run left behind.
The previously indexed version stays searchable until the new one is fully indexed.
"""

import logging
from pathlib import Path

from bson import ObjectId
from pymongo.database import Database

from app.agents.models import LLMBusyError
from app.core.config import Settings
from app.database.mongodb import utcnow
from app.ingestion.chunking import split_pages
from app.ingestion.extract import ExtractionError, extract_pages
from app.ingestion.files import sha256_of
from app.services import audit_service
from app.vectorstore.pinecone_client import ACCESS_SCOPE, KnowledgeBase, vector_id, version_prefix

logger = logging.getLogger(__name__)

# In order. INDEXING means "indexing in Pinecone".
STAGES = ["UPLOADED", "VALIDATING", "PROCESSING", "EXTRACTING_TEXT", "CHUNKING", "GENERATING_EMBEDDINGS",
          "INDEXING", "INDEXED"]
ACTIVE_STATES = ["UPLOADED", "RETRYING", "VALIDATING", "PROCESSING", "EXTRACTING_TEXT", "CHUNKING",
                 "GENERATING_EMBEDDINGS", "INDEXING"]


class IngestionFailed(Exception):
    """A failure with a message that is safe and useful to show the admin."""


def _friendly(exc: Exception) -> str:
    if isinstance(exc, (IngestionFailed, ExtractionError)):
        return str(exc)
    if isinstance(exc, LLMBusyError):
        return "Gemini is rate-limited right now. Wait a minute, then retry."
    name = type(exc).__name__
    module = type(exc).__module__
    if module.startswith("pinecone"):
        return f"Pinecone rejected the request ({name}). Check the index and API key, then retry."
    if module.startswith("google"):
        return f"Gemini embedding request failed ({name}). Check GEMINI_API_KEY and the model, then retry."
    return f"Unexpected error ({name}). Check the backend logs, then retry."


class IngestionPipeline:
    def __init__(self, db: Database, settings: Settings, kb: KnowledgeBase):
        self.db = db
        self.settings = settings
        self.kb = kb

    def _set(self, job_id: ObjectId, document_id: ObjectId, status: str, **extra) -> None:
        now = utcnow()
        self.db.ingestion_jobs.update_one({"_id": job_id}, {"$set": {"status": status, "updated_at": now, **extra}})
        self.db.documents.update_one({"_id": document_id}, {"$set": {"status": status, "updated_at": now}})

    def run(self, job_id: str) -> None:
        # Claim the job atomically, so it can never be processed twice at the same time.
        job = self.db.ingestion_jobs.find_one_and_update(
            {"_id": ObjectId(job_id), "status": {"$in": ["UPLOADED", "RETRYING"]}},
            {"$set": {"status": "VALIDATING", "started_at": utcnow()}},
        )
        if job is None:
            return  # already running or finished
        doc_oid = ObjectId(job["document_id"])
        version_no = job["version_number"]
        try:
            self._run(job["_id"], doc_oid, version_no)
        except Exception as exc:
            message = _friendly(exc)
            logger.exception("Ingestion failed document=%s version=%s", doc_oid, version_no)
            self._set(job["_id"], doc_oid, "FAILED", error_message=message, completed_at=utcnow())
            self.db.documents.update_one({"_id": doc_oid}, {"$set": {"last_error": message}})
            audit_service.record(self.db, action="document.ingestion_failed", resource_type="document",
                                 resource_id=str(doc_oid), metadata={"version": version_no, "error": message},
                                 workspace_id=job.get("workspace_id"))

    def _run(self, job_oid: ObjectId, doc_oid: ObjectId, version_no: int) -> None:
        doc_id = str(doc_oid)
        document = self.db.documents.find_one({"_id": doc_oid})
        version = self.db.document_versions.find_one({"document_id": doc_id, "version_number": version_no})
        if document is None or version is None:
            raise IngestionFailed("The document was deleted before it could be processed.")
        ws = document["workspace_id"]

        self._set(job_oid, doc_oid, "VALIDATING")
        path = Path(version["storage_path"])
        if not path.is_file():
            raise IngestionFailed("The stored file is missing. Replace the document with a new upload.")
        if sha256_of(path) != version["checksum"]:
            raise IngestionFailed("The stored file does not match its checksum. Replace the document.")

        self._set(job_oid, doc_oid, "PROCESSING")
        self._set(job_oid, doc_oid, "EXTRACTING_TEXT")
        pages = extract_pages(path)

        self._set(job_oid, doc_oid, "CHUNKING")
        chunks = split_pages(pages, self.settings.chunk_size, self.settings.chunk_overlap)
        if len(chunks) > self.settings.max_chunks_per_document:
            raise IngestionFailed(
                f"The document is too large ({len(chunks)} chunks; the limit is "
                f"{self.settings.max_chunks_per_document}). Split it into smaller files."
            )

        self._set(job_oid, doc_oid, "GENERATING_EMBEDDINGS", chunk_count=len(chunks))
        vectors = self.kb.embedder.embed_documents([c.text for c in chunks])

        self._set(job_oid, doc_oid, "INDEXING")
        filename = document["original_filename"]
        records = []
        payload = []
        for chunk, values in zip(chunks, vectors, strict=True):
            vid = vector_id(doc_id, version_no, chunk.index)
            metadata = {
                "workspace_id": ws,
                "document_id": doc_id,
                "document_version": version_no,
                "chunk_id": f"chunk-{chunk.index:05d}",
                "filename": filename,
                "access_scope": ACCESS_SCOPE,
                "text": chunk.text,
            }
            if chunk.page_number is not None:
                metadata["page_number"] = chunk.page_number
            payload.append({"id": vid, "values": values, "metadata": metadata})
            records.append({
                "workspace_id": ws, "document_id": doc_id, "version_id": str(version["_id"]),
                "version_number": version_no,
                "chunk_index": chunk.index, "page_number": chunk.page_number, "pinecone_vector_id": vid,
                "metadata": {"filename": filename, "characters": len(chunk.text)},
            })
        self.kb.upsert(payload, ws)
        self.db.document_chunks.delete_many({"document_id": doc_id, "version_number": version_no})
        if records:
            self.db.document_chunks.insert_many(records)

        # Switch search over to the new version, and only then remove the old one (no gap in answers).
        previous = document.get("indexed_version")
        now = utcnow()
        self.db.documents.update_one(
            {"_id": doc_oid},
            {"$set": {"status": "INDEXED", "indexed_version": version_no, "chunk_count": len(chunks),
                      "page_count": len({p.page_number for p in pages if p.page_number}), "last_error": None,
                      "updated_at": now}},
        )
        self.db.ingestion_jobs.update_one(
            {"_id": job_oid},
            {"$set": {"status": "INDEXED", "completed_at": now, "updated_at": now, "error_message": None}},
        )
        if previous and previous != version_no:
            self.kb.delete_prefix(version_prefix(doc_id, previous), ws)
            self.db.document_chunks.delete_many({"document_id": doc_id, "version_number": previous})
        audit_service.record(self.db, action="document.indexed", resource_type="document", resource_id=doc_id,
                             metadata={"version": version_no, "chunks": len(chunks)}, workspace_id=ws)
        logger.info("Indexed document=%s version=%s chunks=%s", doc_id, version_no, len(chunks))


def recover_interrupted_jobs(db: Database) -> int:
    """Jobs left mid-way by a restart can't resume on their own: mark them FAILED so an admin can retry."""
    message = "Processing was interrupted by a server restart. Retry to continue."
    stuck = list(db.ingestion_jobs.find({"status": {"$in": ACTIVE_STATES}}, {"document_id": 1}))
    for job in stuck:
        now = utcnow()
        db.ingestion_jobs.update_one({"_id": job["_id"]}, {"$set": {"status": "FAILED", "error_message": message,
                                                                     "completed_at": now, "updated_at": now}})
        db.documents.update_one({"_id": ObjectId(job["document_id"]), "status": {"$in": ACTIVE_STATES}},
                                {"$set": {"status": "FAILED", "last_error": message, "updated_at": now}})
    return len(stuck)
