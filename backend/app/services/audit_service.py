"""Audit log: who did what, to which resource, and when. Never store passwords or tokens here."""

import logging

from bson import ObjectId
from pymongo.database import Database

from app.database.mongodb import as_utc, utcnow
from app.schemas.admin import AuditLogOut

logger = logging.getLogger(__name__)


def record(
    db: Database,
    *,
    action: str,
    resource_type: str,
    actor_id: str | None = None,
    actor_email: str | None = None,
    resource_id: str | None = None,
    metadata: dict | None = None,
    workspace_id: str | None = None,
) -> None:
    """Write one audit entry. A failure is logged loudly but does not break the user's action."""
    try:
        db.audit_logs.insert_one({
            "workspace_id": workspace_id,
            "actor_id": actor_id,
            "actor_email": actor_email,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "timestamp": utcnow(),
            "metadata": metadata or {},
        })
    except Exception:
        logger.exception("AUDIT WRITE FAILED action=%s resource=%s:%s", action, resource_type, resource_id)


def to_out(doc: dict) -> AuditLogOut:
    return AuditLogOut(
        id=str(doc["_id"]),
        actor_id=doc.get("actor_id"),
        actor_email=doc.get("actor_email"),
        action=doc["action"],
        resource_type=doc["resource_type"],
        resource_id=doc.get("resource_id"),
        timestamp=as_utc(doc["timestamp"]),
        metadata=doc.get("metadata") or {},
    )


def list_logs(db: Database, *, workspace_id: str, page: int, page_size: int, action: str | None = None,
              actor_id: str | None = None) -> tuple[list[AuditLogOut], int]:
    query: dict = {"workspace_id": workspace_id}
    if action:
        query["action"] = action
    if actor_id and ObjectId.is_valid(actor_id):
        query["actor_id"] = actor_id
    total = db.audit_logs.count_documents(query)
    cursor = db.audit_logs.find(query).sort("timestamp", -1).skip((page - 1) * page_size).limit(page_size)
    return [to_out(d) for d in cursor], total
