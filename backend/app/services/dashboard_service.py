"""Admin dashboard numbers, all counted live from MongoDB (nothing hardcoded)."""

from pymongo.database import Database

from app.database.mongodb import as_utc
from app.schemas.admin import DashboardOut, DocumentCounts, IngestionStats, RecentDocument
from app.services import audit_service

PROCESSING_STATES = ["UPLOADED", "VALIDATING", "PROCESSING", "EXTRACTING_TEXT", "CHUNKING",
                     "GENERATING_EMBEDDINGS", "INDEXING", "RETRYING"]


def build_dashboard(db: Database, workspace_id: str) -> DashboardOut:
    docs = db.documents
    ws = {"workspace_id": workspace_id}
    recent_docs = docs.find(ws, {"original_filename": 1, "status": 1, "created_at": 1}).sort("created_at", -1).limit(5)
    recent_activity = db.audit_logs.find(ws).sort("timestamp", -1).limit(10)

    return DashboardOut(
        documents=DocumentCounts(
            total=docs.count_documents({**ws, "status": {"$ne": "DELETING"}}),
            indexed=docs.count_documents({**ws, "status": "INDEXED"}),
            processing=docs.count_documents({**ws, "status": {"$in": PROCESSING_STATES}}),
            failed=docs.count_documents({**ws, "status": "FAILED"}),
        ),
        ingestion=IngestionStats(
            succeeded=db.ingestion_jobs.count_documents({**ws, "status": "INDEXED"}),
            failed=db.ingestion_jobs.count_documents({**ws, "status": "FAILED"}),
        ),
        total_users=db.users.count_documents(ws),
        total_employees=db.users.count_documents({**ws, "role": "EMPLOYEE"}),
        total_admins=db.users.count_documents({**ws, "role": "ADMIN"}),
        active_users=db.users.count_documents({**ws, "is_active": True}),
        recent_documents=[
            RecentDocument(id=str(d["_id"]), original_filename=d.get("original_filename", ""),
                           status=d.get("status", ""), created_at=as_utc(d["created_at"]))
            for d in recent_docs
        ],
        recent_activity=[audit_service.to_out(a) for a in recent_activity],
    )
