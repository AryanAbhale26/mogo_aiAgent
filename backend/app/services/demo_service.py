"""The public demo account: tell the owner when it's used up, and reset it from a link in that email.

Reset = refill the question allowance, delete the documents the demo account uploaded
(the sample documents someone else uploaded stay), and delete the demo account's chats.

The reset link needs no login, so it is protected like a password-reset link: a long random
token, stored only as a hash, valid for DEMO_RESET_EXPIRE_DAYS, and usable once.
"""

import logging
import re
from datetime import timedelta
from html import escape

from bson import ObjectId
from pymongo.database import Database

from app.core.config import Settings
from app.core.security import hash_token, new_refresh_token
from app.database.mongodb import as_utc, utcnow
from app.integrations.email_client import Mailer
from app.services import audit_service, document_service
from app.vectorstore.pinecone_client import KnowledgeBase

logger = logging.getLogger(__name__)

INVALID_LINK = "This reset link is invalid, already used or expired."


class DemoResetError(Exception):
    def __init__(self, message: str = INVALID_LINK, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def new_reset_token(db: Database, settings: Settings, user: dict) -> str:
    user_id = str(user["_id"])
    token = new_refresh_token()
    now = utcnow()
    db.demo_reset_tokens.delete_many({"user_id": user_id})  # only the newest link works
    db.demo_reset_tokens.insert_one({
        "user_id": user_id,
        "token_hash": hash_token(token),
        "created_at": now,
        "expires_at": now + timedelta(days=settings.demo_reset_expire_days),
    })
    return token


def notify_used_up(db: Database, settings: Settings, mailer: Mailer, user: dict) -> None:
    """Email the owner that the demo is used up, with a reset link. Runs in the background."""
    if not settings.demo_notify_email:
        logger.warning("Demo account used up, but DEMO_NOTIFY_EMAIL is not set: no email sent")
        return
    token = new_reset_token(db, settings, user)
    link = f"{settings.frontend_url.rstrip('/')}/demo-reset?token={token}"
    limit = user.get("question_limit")
    days = settings.demo_reset_expire_days
    text = (
        f"The Mogo demo account ({user['email']}) has used all {limit} questions.\n\n"
        f"Open this link to reset it. Resetting gives it {limit} new questions and deletes the documents\n"
        f"and chats the demo visitors created:\n\n{link}\n\n"
        f"The link works once, for {days} days.\n\n— Mogo"
    )
    html = (
        f"<p>The Mogo demo account (<b>{escape(user['email'])}</b>) has used all {limit} questions.</p>"
        f"<p>Resetting gives it {limit} new questions and deletes the documents and chats the demo "
        f"visitors created.</p>"
        f'<p><a href="{escape(link)}" style="display:inline-block;padding:10px 18px;background:#111;'
        f'color:#fff;text-decoration:none;border-radius:6px">Reset the demo</a></p>'
        f"<p>The link works once, for {days} days.</p><p>— Mogo</p>"
    )
    try:
        mailer.send(to=settings.demo_notify_email, subject="Your Mogo demo was fully used", text=text, html=html)
        logger.info("Demo used-up email sent")
    except Exception as exc:  # never crash the background task
        logger.error("Demo used-up email failed: %s", type(exc).__name__)
    audit_service.record(db, action="demo.used_up", resource_type="user", resource_id=str(user["_id"]),
                         actor_email=user["email"], workspace_id=user.get("workspace_id"),
                         metadata={"limit": limit})


def _token_doc(db: Database, token: str) -> dict:
    found = db.demo_reset_tokens.find_one({"token_hash": hash_token(token)})
    # MongoDB removes expired tokens only about once a minute, so check the time too.
    if found is None or as_utc(found["expires_at"]) <= utcnow():
        raise DemoResetError()
    return found


def _demo_user(db: Database, user_id: str) -> dict:
    user = db.users.find_one({"_id": ObjectId(user_id)}) if ObjectId.is_valid(user_id) else None
    if user is None or not user.get("is_demo"):
        raise DemoResetError()
    return user


def _demo_sessions(user_id: str) -> dict:
    """Every conversation of the demo account: from all visits ("<id>:<visit>") and older ones ("<id>")."""
    return {"user_id": {"$regex": f"^{re.escape(user_id)}(:|$)"}}


def preview(db: Database, token: str) -> dict:
    """What a reset would wipe, shown on the reset page before the button is pressed."""
    user = _demo_user(db, _token_doc(db, token)["user_id"])
    user_id = str(user["_id"])
    return {
        "email": user["email"],
        "question_limit": user.get("question_limit") or 0,
        "questions_left": user.get("questions_left") or 0,
        "documents": db.documents.count_documents({"workspace_id": user["workspace_id"], "uploaded_by": user_id}),
        "conversations": db.chat_sessions.count_documents(_demo_sessions(user_id)),
    }


def reset(db: Database, settings: Settings, kb: KnowledgeBase, token: str) -> dict:
    """Use the link once: wipe the demo's uploads and chats, refill its questions."""
    found = db.demo_reset_tokens.find_one_and_delete({"token_hash": hash_token(token)})
    if found is None or as_utc(found["expires_at"]) <= utcnow():
        raise DemoResetError()
    user = _demo_user(db, found["user_id"])
    user_id = str(user["_id"])

    deleted_docs, kept_docs = 0, 0
    for doc in db.documents.find({"workspace_id": user["workspace_id"], "uploaded_by": user_id}, {"_id": 1}):
        try:
            document_service.delete(db, settings, kb, str(doc["_id"]), user)
            deleted_docs += 1
        except document_service.DocumentError:
            kept_docs += 1  # still processing, or Pinecone failed; the next reset tries again

    session_ids = [str(s["_id"]) for s in db.chat_sessions.find(_demo_sessions(user_id), {"_id": 1})]
    db.chat_messages.delete_many({"session_id": {"$in": session_ids}})
    db.chat_sessions.delete_many(_demo_sessions(user_id))

    db.users.update_one({"_id": user["_id"]}, {"$set": {"questions_left": user.get("question_limit") or 0,
                                                        "updated_at": utcnow()}})
    db.demo_reset_tokens.delete_many({"user_id": user_id})
    summary = {"documents_deleted": deleted_docs, "documents_kept": kept_docs,
               "conversations_deleted": len(session_ids), "questions_left": user.get("question_limit") or 0}
    audit_service.record(db, action="demo.reset", resource_type="user", resource_id=user_id,
                         actor_email="link:demo_reset", workspace_id=user.get("workspace_id"), metadata=summary)
    return summary
