"""'Forgot password': email a one-time link, then let its holder set a new password.

Safety rules:
- The answer to "send me a link" is the same whether or not the email exists,
  so nobody can use it to find out who has an account.
- Only a hash of the link's token is stored, like refresh tokens and passwords.
- A link works once, for PASSWORD_RESET_EXPIRE_MINUTES, and asking again cancels older links.
- Setting the new password signs the user out everywhere.
"""

import logging
from datetime import timedelta
from html import escape

from pymongo.database import Database

from app.core.config import Settings
from app.core.security import hash_token, new_refresh_token
from app.database.mongodb import as_utc, utcnow
from app.integrations.email_client import Mailer
from app.services import audit_service, user_service

logger = logging.getLogger(__name__)

INVALID_LINK = "This reset link is invalid or has expired. Ask for a new one."


class ResetError(Exception):
    def __init__(self, message: str = INVALID_LINK):
        super().__init__(message)
        self.message = message


def request_reset(db: Database, settings: Settings, *, email: str, ip: str) -> tuple[dict, str] | None:
    """Make a reset token for an active user. Returns (user, token), or None when no email should be sent."""
    user = user_service.get_by_email(db, email)
    if user is None or not user["is_active"]:
        audit_service.record(db, action="auth.password_reset_requested", resource_type="user",
                             resource_id=str(user["_id"]) if user else None,
                             actor_email=user_service.normalize_email(email),
                             metadata={"ip": ip, "sent": False},
                             workspace_id=user.get("workspace_id") if user else None)
        return None

    user_id = str(user["_id"])
    token = new_refresh_token()  # long random URL-safe string
    now = utcnow()
    db.password_reset_tokens.delete_many({"user_id": user_id})  # only the newest link works
    db.password_reset_tokens.insert_one({
        "user_id": user_id,
        "token_hash": hash_token(token),
        "created_at": now,
        "expires_at": now + timedelta(minutes=settings.password_reset_expire_minutes),
    })
    audit_service.record(db, action="auth.password_reset_requested", resource_type="user", resource_id=user_id,
                         actor_email=user["email"], metadata={"ip": ip, "sent": True},
                         workspace_id=user.get("workspace_id"))
    return user, token


def reset_link(settings: Settings, token: str) -> str:
    return f"{settings.frontend_url.rstrip('/')}/reset-password?token={token}"


def send_reset_email(mailer: Mailer, settings: Settings, *, to: str, name: str, token: str) -> None:
    """Runs after the response is sent, so a slow mail server never delays (or reveals) anything."""
    link = reset_link(settings, token)
    minutes = settings.password_reset_expire_minutes
    text = (
        f"Hi {name},\n\n"
        f"Someone asked to reset the password for your Mogo account.\n"
        f"Open this link to choose a new password (it works once, for {minutes} minutes):\n\n"
        f"{link}\n\n"
        f"If it wasn't you, ignore this email: your password stays the same.\n\n"
        f"— Mogo"
    )
    html = (
        f"<p>Hi {escape(name)},</p>"
        f"<p>Someone asked to reset the password for your Mogo account.</p>"
        f'<p><a href="{escape(link)}" style="display:inline-block;padding:10px 18px;background:#111;'
        f'color:#fff;text-decoration:none;border-radius:6px">Choose a new password</a></p>'
        f"<p>The link works once, for {minutes} minutes.</p>"
        f"<p>If it wasn't you, ignore this email: your password stays the same.</p>"
        f"<p>— Mogo</p>"
    )
    try:
        mailer.send(to=to, subject="Reset your Mogo password", text=text, html=html)
        logger.info("Password reset email sent")
    except Exception as exc:  # never crash the background task; the log shows what went wrong
        logger.error("Password reset email failed: %s", type(exc).__name__)


def reset_password(db: Database, *, token: str, new_password: str) -> dict:
    """Use a reset link once. Raises ResetError or user_service.UserError (password rules)."""
    user_service.check_new_password(new_password)  # check first, so a bad password doesn't use up the link
    found = db.password_reset_tokens.find_one_and_delete({"token_hash": hash_token(token)})
    # MongoDB deletes expired tokens only about once a minute, so check the time too.
    if found is None or as_utc(found["expires_at"]) <= utcnow():
        raise ResetError()
    user = user_service.get_by_id(db, found["user_id"])
    if user is None or not user["is_active"]:
        raise ResetError()
    user_service.set_password(db, email=user["email"], new_password=new_password)
    db.password_reset_tokens.delete_many({"user_id": found["user_id"]})
    audit_service.record(db, action="auth.password_reset_completed", resource_type="user",
                         resource_id=found["user_id"], actor_id=found["user_id"], actor_email=user["email"],
                         workspace_id=user.get("workspace_id"))
    return user
