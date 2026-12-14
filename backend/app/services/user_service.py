"""Users: create, list, update. Business rules that protect admin access live here."""

import re

from bson import ObjectId
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.core.security import hash_password
from app.database.mongodb import as_utc, utcnow
from app.schemas.users import UserOut


class UserError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def normalize_email(email: str) -> str:
    return email.strip().lower()


def to_out(doc: dict, workspace_name: str | None = None) -> UserOut:
    return UserOut(
        id=str(doc["_id"]),
        name=doc["name"],
        email=doc["email"],
        role=doc["role"],
        is_active=doc["is_active"],
        created_at=as_utc(doc["created_at"]),
        updated_at=as_utc(doc["updated_at"]),
        last_login_at=as_utc(doc["last_login_at"]) if doc.get("last_login_at") else None,
        workspace_id=doc.get("workspace_id"),
        workspace_name=workspace_name,
    )


def to_out_with_workspace(db: Database, doc: dict) -> UserOut:
    ws = db.workspaces.find_one({"_id": ObjectId(doc["workspace_id"])}, {"name": 1}) if ObjectId.is_valid(
        doc.get("workspace_id") or "") else None
    return to_out(doc, ws["name"] if ws else None)


def get_by_id(db: Database, user_id: str) -> dict | None:
    if not ObjectId.is_valid(user_id):
        return None
    return db.users.find_one({"_id": ObjectId(user_id)})


def get_in_workspace(db: Database, workspace_id: str, user_id: str) -> dict | None:
    """A user only if they belong to this workspace (other workspaces' users look like "not found")."""
    if not ObjectId.is_valid(user_id):
        return None
    return db.users.find_one({"_id": ObjectId(user_id), "workspace_id": workspace_id})


def get_by_email(db: Database, email: str) -> dict | None:
    return db.users.find_one({"email": normalize_email(email)})


def create_user(db: Database, *, name: str, email: str, password: str, role: str,
                workspace_id: str | None) -> dict:
    if (role == "SUPERADMIN") != (workspace_id is None):
        raise ValueError("Only the SUPERADMIN has no workspace, and the SUPERADMIN never has one.")
    now = utcnow()
    doc = {
        "workspace_id": workspace_id,
        "name": name.strip(),
        "email": normalize_email(email),
        "password_hash": hash_password(password),
        "role": role,
        "is_active": True,
        "created_at": now,
        "updated_at": now,
        "last_login_at": None,
    }
    try:
        result = db.users.insert_one(doc)
    except DuplicateKeyError:
        raise UserError("A user with this email already exists.", 409) from None
    doc["_id"] = result.inserted_id
    return doc


def list_users(db: Database, *, workspace_id: str, page: int, page_size: int, search: str | None = None,
               role: str | None = None) -> tuple[list[UserOut], int]:
    query: dict = {"workspace_id": workspace_id}
    if search:
        pattern = re.escape(search.strip())
        query["$or"] = [{"name": {"$regex": pattern, "$options": "i"}},
                        {"email": {"$regex": pattern, "$options": "i"}}]
    if role:
        query["role"] = role
    total = db.users.count_documents(query)
    cursor = db.users.find(query).sort("created_at", -1).skip((page - 1) * page_size).limit(page_size)
    return [to_out(d) for d in cursor], total


def _active_admin_count(db: Database, workspace_id: str) -> int:
    return db.users.count_documents({"workspace_id": workspace_id, "role": "ADMIN", "is_active": True})


def update_user(db: Database, *, actor: dict, user_id: str, name: str | None, role: str | None,
                is_active: bool | None) -> tuple[dict, dict]:
    """Returns (updated user, changes made). Enforces: same workspace, no self-demotion/deactivation,
    and every workspace keeps at least one active admin."""
    target = get_in_workspace(db, actor["workspace_id"], user_id)
    if target is None:
        raise UserError("User not found.", 404)

    is_self = target["_id"] == actor["_id"]
    changes: dict = {}
    if name is not None and name.strip() != target["name"]:
        changes["name"] = name.strip()
    if role is not None and role != target["role"]:
        if is_self:
            raise UserError("You can't change your own role.", 403)
        changes["role"] = role
    if is_active is not None and is_active != target["is_active"]:
        if is_self:
            raise UserError("You can't deactivate your own account.", 403)
        changes["is_active"] = is_active

    removes_admin = target["role"] == "ADMIN" and target["is_active"] and (
        changes.get("role") == "EMPLOYEE" or changes.get("is_active") is False
    )
    if removes_admin and _active_admin_count(db, target["workspace_id"]) <= 1:
        raise UserError("This is the last active admin. Make someone else an admin first.", 409)

    if changes:
        changes["updated_at"] = utcnow()
        db.users.update_one({"_id": target["_id"]}, {"$set": changes})
        if changes.get("is_active") is False or "role" in changes:
            # Sign the user out everywhere so the change takes effect immediately.
            db.refresh_tokens.delete_many({"user_id": str(target["_id"])})
        target.update(changes)
    return target, {k: v for k, v in changes.items() if k != "updated_at"}


MIN_PASSWORD_CHARS = 10
MAX_PASSWORD_BYTES = 72  # bcrypt can't hash anything longer


def check_new_password(password: str) -> None:
    if len(password) < MIN_PASSWORD_CHARS:
        raise UserError(f"The password must be at least {MIN_PASSWORD_CHARS} characters.")
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise UserError(f"The password must be at most {MAX_PASSWORD_BYTES} bytes.")


def set_password(db: Database, *, email: str, new_password: str) -> dict:
    """Give the user with this email a new password and sign them out everywhere.

    Used by the reset_password command and the "forgot password" email flow."""
    check_new_password(new_password)
    user = get_by_email(db, email)
    if user is None:
        raise UserError("No user with this email.", 404)
    db.users.update_one({"_id": user["_id"]},
                        {"$set": {"password_hash": hash_password(new_password), "updated_at": utcnow()}})
    # Anyone still signed in with the old password is signed out.
    db.refresh_tokens.delete_many({"user_id": str(user["_id"])})
    return user
