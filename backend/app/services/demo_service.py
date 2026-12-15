"""The public demo account: tell the owner when it's used up, and reset it from a link in that email.

Reset = refill the question allowance and clear the demo company: delete every document and
every conversation in it, so the next visitor starts from an empty company.

The reset link needs no login, so it is protected like a password-reset link: a long random
token, stored only as a hash, valid for DEMO_RESET_EXPIRE_DAYS, and usable once.
"""

import logging
from datetime import timedelta

from bson import ObjectId
from pymongo.database import Database

from app.core.config import Settings
from app.core.security import hash_token, new_refresh_token
from app.database.mongodb import as_utc, utcnow
from app.integrations.email_client import Mailer
from app.integrations.email_templates import Email, render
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
    ws = {"workspace_id": user["workspace_id"]}
    text, html = render(Email(
        subject="Your Mogo demo was fully used",
        title="The demo has used all its questions",
        preheader=f"The public demo account has used all {limit} questions. Reset it with one click.",
        paragraphs=["A visitor has used every question available on the public Mogo demo account, so the "
                    "demo is locked until you reset it.",
                    "Resetting gives the demo a fresh set of questions and clears everything visitors created "
                    "in the Demo company, so the next visitor starts clean."],
        details=[("Demo account", user["email"]),
                 ("Questions used", f"{limit} of {limit}"),
                 ("Documents in the Demo company", str(db.documents.count_documents(ws))),
                 ("Conversations", str(db.chat_sessions.count_documents(ws)))],
        button=("Reset the demo", link),
        note=f"One click resets the demo. The link works once and expires in {days} days.",
        footer="You're receiving this because you're the owner of the Mogo demo (DEMO_NOTIFY_EMAIL).",
    ))
    try:
        mailer.send(to=settings.demo_notify_email, subject="Your Mogo demo was fully used", text=text,
                    html=html)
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


def preview(db: Database, token: str) -> dict:
    """What a reset would wipe, shown on the reset page before the button is pressed."""
    user = _demo_user(db, _token_doc(db, token)["user_id"])
    ws = {"workspace_id": user["workspace_id"]}
    return {
        "email": user["email"],
        "question_limit": user.get("question_limit") or 0,
        "questions_left": user.get("questions_left") or 0,
        "documents": db.documents.count_documents(ws),
        "conversations": db.chat_sessions.count_documents(ws),
    }


def reset(db: Database, settings: Settings, kb: KnowledgeBase, token: str) -> dict:
    """Use the link once: clear every document and chat in the demo company, refill its questions."""
    found = db.demo_reset_tokens.find_one_and_delete({"token_hash": hash_token(token)})
    if found is None or as_utc(found["expires_at"]) <= utcnow():
        raise DemoResetError()
    user = _demo_user(db, found["user_id"])
    user_id = str(user["_id"])

    ws = {"workspace_id": user["workspace_id"]}
    deleted_docs, kept_docs = 0, 0
    for doc in db.documents.find(ws, {"_id": 1}):
        try:
            document_service.delete(db, settings, kb, str(doc["_id"]), user)
            deleted_docs += 1
        except document_service.DocumentError:
            kept_docs += 1  # still processing, or Pinecone failed; the next reset tries again

    session_ids = [str(s["_id"]) for s in db.chat_sessions.find(ws, {"_id": 1})]
    db.chat_messages.delete_many({"session_id": {"$in": session_ids}})
    db.chat_sessions.delete_many(ws)

    db.users.update_one({"_id": user["_id"]}, {"$set": {"questions_left": user.get("question_limit") or 0,
                                                        "updated_at": utcnow()}})
    db.demo_reset_tokens.delete_many({"user_id": user_id})
    summary = {"documents_deleted": deleted_docs, "documents_kept": kept_docs,
               "conversations_deleted": len(session_ids), "questions_left": user.get("question_limit") or 0}
    audit_service.record(db, action="demo.reset", resource_type="user", resource_id=user_id,
                         actor_email="link:demo_reset", workspace_id=user.get("workspace_id"), metadata=summary)
    return summary


def notify_reset_done(settings: Settings, mailer: Mailer, summary: dict) -> None:
    """Confirm to the owner that the demo was reset, and what was cleared. Runs in the background."""
    if not settings.demo_notify_email:
        return
    when = utcnow().strftime("%d %b %Y, %H:%M UTC")
    details = [("Questions available", str(summary["questions_left"])),
               ("Documents deleted", str(summary["documents_deleted"])),
               ("Conversations deleted", str(summary["conversations_deleted"])),
               ("Reset at", when)]
    if summary.get("documents_kept"):
        details.insert(2, ("Documents kept (still processing)", str(summary["documents_kept"])))
    text, html = render(Email(
        subject="Your Mogo demo has been reset",
        title="The demo is ready again",
        preheader=f"The demo was reset: {summary['questions_left']} questions available.",
        paragraphs=["The public Mogo demo account has been reset. The next visitor starts with a clean Demo "
                    "company and a full set of questions."],
        details=details,
        button=("Open Mogo", settings.frontend_url),
        note="You'll get another email when the demo's questions are used up again.",
        footer="You're receiving this because you're the owner of the Mogo demo (DEMO_NOTIFY_EMAIL).",
    ))
    try:
        mailer.send(to=settings.demo_notify_email, subject="Your Mogo demo has been reset", text=text, html=html)
        logger.info("Demo reset confirmation email sent")
    except Exception as exc:  # never crash the background task
        logger.error("Demo reset confirmation email failed: %s", type(exc).__name__)
