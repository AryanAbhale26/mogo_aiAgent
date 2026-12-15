"""Login, token refresh and logout."""

from datetime import timedelta

from pymongo.database import Database

from app.core.config import Settings
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    hash_token,
    new_refresh_token,
    new_visit_id,
    verify_password,
)
from app.database.mongodb import as_utc, utcnow
from app.services import audit_service, user_service, workspace_service

SUSPENDED = "Your company's workspace is suspended. Contact the Mogo team."


def workspace_active(db: Database, user: dict) -> bool:
    if user["role"] == "SUPERADMIN":
        return True  # belongs to no company, so no company can be suspended under them
    ws = workspace_service.get(db, user.get("workspace_id"))
    return ws is not None and ws["is_active"]


class AuthError(Exception):
    def __init__(self, message: str = "Email or password is incorrect."):
        super().__init__(message)
        self.message = message


def _issue_refresh_token(db: Database, settings: Settings, user_id: str, visit: str) -> str:
    token = new_refresh_token()
    now = utcnow()
    db.refresh_tokens.insert_one({
        "token_hash": hash_token(token),
        "user_id": user_id,
        "visit": visit,
        "created_at": now,
        "expires_at": now + timedelta(minutes=settings.jwt_refresh_token_expire_minutes),
    })
    return token


def login(db: Database, settings: Settings, *, email: str, password: str, ip: str) -> tuple[dict, str, str]:
    """Returns (user, access_token, refresh_token). Same error for unknown email and wrong password."""
    user = user_service.get_by_email(db, email)
    password_ok = verify_password(password, user["password_hash"] if user else DUMMY_PASSWORD_HASH)

    if user is None or not password_ok or not user["is_active"]:
        reason = "unknown_email" if user is None else ("inactive" if password_ok else "wrong_password")
        audit_service.record(db, action="auth.login_failed", resource_type="user",
                             resource_id=str(user["_id"]) if user else None,
                             actor_email=user_service.normalize_email(email), metadata={"reason": reason, "ip": ip},
                             workspace_id=user.get("workspace_id") if user else None)
        if user is not None and password_ok and not user["is_active"]:
            raise AuthError("This account is deactivated. Contact an administrator.")
        raise AuthError()

    if not workspace_active(db, user):
        audit_service.record(db, action="auth.login_failed", resource_type="user", resource_id=str(user["_id"]),
                             actor_email=user["email"], metadata={"reason": "workspace_suspended", "ip": ip},
                             workspace_id=user.get("workspace_id"))
        raise AuthError(SUSPENDED)

    user_id = str(user["_id"])
    db.users.update_one({"_id": user["_id"]}, {"$set": {"last_login_at": utcnow()}})
    audit_service.record(db, action="auth.login_succeeded", resource_type="user", resource_id=user_id,
                         actor_id=user_id, actor_email=user["email"], metadata={"ip": ip},
                         workspace_id=user.get("workspace_id"))
    visit = new_visit_id()
    access = create_access_token(settings, user_id=user_id, role=user["role"], visit=visit)
    return user, access, _issue_refresh_token(db, settings, user_id, visit)


def refresh(db: Database, settings: Settings, refresh_token: str) -> tuple[dict, str, str]:
    """Swap a valid refresh token for a new pair (the old one stops working)."""
    record = db.refresh_tokens.find_one_and_delete({"token_hash": hash_token(refresh_token)})
    if record is None or as_utc(record["expires_at"]) <= utcnow():
        raise AuthError("Your session has ended. Sign in again.")
    user = user_service.get_by_id(db, record["user_id"])
    if user is None or not user["is_active"] or not workspace_active(db, user):
        raise AuthError("Your session has ended. Sign in again.")
    visit = record.get("visit") or new_visit_id()  # the same visit continues after a refresh
    access = create_access_token(settings, user_id=str(user["_id"]), role=user["role"], visit=visit)
    return user, access, _issue_refresh_token(db, settings, str(user["_id"]), visit)


def logout(db: Database, refresh_token: str | None, user: dict | None) -> None:
    if refresh_token:
        db.refresh_tokens.delete_one({"token_hash": hash_token(refresh_token)})
    if user is not None:
        audit_service.record(db, action="auth.logout", resource_type="user", resource_id=str(user["_id"]),
                             actor_id=str(user["_id"]), actor_email=user["email"],
                             workspace_id=user.get("workspace_id"))
