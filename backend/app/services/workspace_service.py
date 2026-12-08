"""Workspaces: one per customer company. Everything a company owns carries its workspace_id."""

import re

from bson import ObjectId
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.database.mongodb import as_utc, utcnow
from app.schemas.workspaces import WorkspaceOut

# Collections whose records carry a workspace_id. Chats are tied to one user, and the user to one workspace.
OWNED_COLLECTIONS = ("users", "documents", "document_versions", "document_chunks", "ingestion_jobs", "audit_logs")


class WorkspaceError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug[:50] or "workspace"


def get(db: Database, workspace_id: str | None) -> dict | None:
    if not workspace_id or not ObjectId.is_valid(workspace_id):
        return None
    return db.workspaces.find_one({"_id": ObjectId(workspace_id)})


def create(db: Database, name: str) -> dict:
    name = " ".join(name.split())
    if not name:
        raise WorkspaceError("Give the workspace a name.")
    now = utcnow()
    doc = {"name": name, "slug": slugify(name), "is_active": True, "created_at": now, "updated_at": now}
    try:
        doc["_id"] = db.workspaces.insert_one(doc).inserted_id
    except DuplicateKeyError:
        raise WorkspaceError(f"A workspace called '{name}' already exists.", 409) from None
    return doc


def to_out(db: Database, ws: dict, with_counts: bool = True) -> WorkspaceOut:
    wid = str(ws["_id"])
    counts = {}
    if with_counts:
        counts = {
            "user_count": db.users.count_documents({"workspace_id": wid}),
            "admin_count": db.users.count_documents({"workspace_id": wid, "role": "ADMIN"}),
            "document_count": db.documents.count_documents({"workspace_id": wid}),
        }
    return WorkspaceOut(id=wid, name=ws["name"], slug=ws["slug"], is_active=ws["is_active"],
                        created_at=as_utc(ws["created_at"]), updated_at=as_utc(ws["updated_at"]), **counts)


def list_all(db: Database) -> list[WorkspaceOut]:
    return [to_out(db, ws) for ws in db.workspaces.find().sort("created_at", 1)]


def update(db: Database, workspace_id: str, *, actor: dict, name: str | None,
           is_active: bool | None) -> tuple[dict, dict]:
    ws = get(db, workspace_id)
    if ws is None:
        raise WorkspaceError("Workspace not found.", 404)
    changes: dict = {}
    if name is not None and " ".join(name.split()) != ws["name"]:
        changes["name"] = " ".join(name.split())
        changes["slug"] = slugify(changes["name"])
    if is_active is not None and is_active != ws["is_active"]:
        changes["is_active"] = is_active
    if changes:
        changes["updated_at"] = utcnow()
        try:
            db.workspaces.update_one({"_id": ws["_id"]}, {"$set": changes})
        except DuplicateKeyError:
            raise WorkspaceError(f"A workspace called '{changes['name']}' already exists.", 409) from None
        if changes.get("is_active") is False:
            # Sign everyone in the workspace out at once.
            ids = [str(u["_id"]) for u in db.users.find({"workspace_id": workspace_id}, {"_id": 1})]
            db.refresh_tokens.delete_many({"user_id": {"$in": ids}})
        ws.update(changes)
    return ws, {k: v for k, v in changes.items() if k not in ("updated_at", "slug")}


def migrate_to_workspaces(db: Database, default_name: str) -> str | None:
    """One-time upgrade of data created before workspaces existed. Safe to run on every start.

    Records without a workspace move into a default workspace.
    """
    missing = any(db[c].count_documents({"workspace_id": {"$exists": False}}, limit=1) for c in OWNED_COLLECTIONS)
    if not missing:
        return None
    ws = db.workspaces.find_one({"slug": slugify(default_name)}) or create(db, default_name)
    wid = str(ws["_id"])
    for collection in OWNED_COLLECTIONS:
        db[collection].update_many({"workspace_id": {"$exists": False}}, {"$set": {"workspace_id": wid}})
    return wid


def migrate_platform_owner(db: Database) -> int:
    """Earlier versions marked the root account as a company admin with an "owner" flag.

    That account becomes the SUPERADMIN: it leaves its company and keeps only the platform console.
    """
    owners = list(db.users.find({"is_platform_owner": True}, {"_id": 1}))
    for user in owners:
        db.users.update_one({"_id": user["_id"]}, {"$set": {"role": "SUPERADMIN", "workspace_id": None},
                                                   "$unset": {"is_platform_owner": ""}})
        db.refresh_tokens.delete_many({"user_id": str(user["_id"])})  # sign in again with the new role
    return len(owners)


def migrate_chat_sessions(db: Database) -> int:
    """Conversations started before they were tied to a company take their owner's company."""
    moved = 0
    for session in db.chat_sessions.find({"workspace_id": {"$exists": False}}, {"user_id": 1}):
        user = db.users.find_one({"_id": ObjectId(session["user_id"])}, {"workspace_id": 1}) if ObjectId.is_valid(
            session["user_id"]) else None
        db.chat_sessions.update_one({"_id": session["_id"]},
                                    {"$set": {"workspace_id": (user or {}).get("workspace_id")}})
        moved += 1
    return moved
