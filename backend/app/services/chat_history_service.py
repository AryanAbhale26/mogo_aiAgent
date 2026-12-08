"""Chat sessions and messages. Every read and write checks that the session belongs to the user."""

from bson import ObjectId
from pymongo.database import Database

from app.database.mongodb import as_utc, utcnow
from app.schemas.chat import ChatResponse, SessionDetail, SessionOut, StoredMessage


class SessionNotFound(Exception):
    pass


def _title_from(question: str) -> str:
    clean = " ".join(question.split())
    return clean if len(clean) <= 60 else clean[:57] + "..."


def _owned(db: Database, user_id: str, session_id: str, workspace_id: str) -> dict:
    if not ObjectId.is_valid(session_id):
        raise SessionNotFound
    doc = db.chat_sessions.find_one({"_id": ObjectId(session_id), "user_id": user_id, "workspace_id": workspace_id})
    if doc is None:  # same answer for "missing" and "someone else's", so ids can't be probed
        raise SessionNotFound
    return doc


def _session_out(doc: dict) -> SessionOut:
    return SessionOut(id=str(doc["_id"]), title=doc["title"], created_at=as_utc(doc["created_at"]),
                      updated_at=as_utc(doc["updated_at"]))


def create_session(db: Database, user_id: str, workspace_id: str, title: str = "New conversation") -> SessionOut:
    """Conversations belong to a user AND a company (the super admin chats in many companies)."""
    now = utcnow()
    doc = {"user_id": user_id, "workspace_id": workspace_id, "title": title, "created_at": now, "updated_at": now}
    doc["_id"] = db.chat_sessions.insert_one(doc).inserted_id
    return _session_out(doc)


def start_or_continue(db: Database, user_id: str, workspace_id: str, session_id: str | None, question: str) -> str:
    """Returns the session id to use, creating one titled after the first question."""
    if session_id:
        session = _owned(db, user_id, session_id, workspace_id)
        if session["title"] == "New conversation":
            db.chat_sessions.update_one({"_id": session["_id"]}, {"$set": {"title": _title_from(question)}})
        return session_id
    return create_session(db, user_id, workspace_id, _title_from(question)).id


def add_user_message(db: Database, user_id: str, session_id: str, question: str) -> str:
    now = utcnow()
    result = db.chat_messages.insert_one({
        "session_id": session_id, "user_id": user_id, "role": "user", "content": question,
        "citations": [], "created_at": now,
    })
    db.chat_sessions.update_one({"_id": ObjectId(session_id)}, {"$set": {"updated_at": now}})
    return str(result.inserted_id)


def add_assistant_message(db: Database, user_id: str, session_id: str, response: ChatResponse) -> str:
    now = utcnow()
    result = db.chat_messages.insert_one({
        "session_id": session_id, "user_id": user_id, "role": "assistant", "content": response.answer,
        "citations": [c.model_dump() for c in response.citations],
        "trace": [t.model_dump() for t in response.trace],
        "source_used": response.source_used,
        "grounded": response.grounded,
        "judge": response.judge.model_dump() if response.judge else None,
        "rewrites": response.rewrites,
        "latency_ms": response.latency_ms,
        "created_at": now,
    })
    db.chat_sessions.update_one({"_id": ObjectId(session_id)}, {"$set": {"updated_at": now}})
    return str(result.inserted_id)


def list_sessions(db: Database, user_id: str, workspace_id: str, *, page: int,
                  page_size: int) -> tuple[list[SessionOut], int]:
    query = {"user_id": user_id, "workspace_id": workspace_id}
    total = db.chat_sessions.count_documents(query)
    cursor = db.chat_sessions.find(query).sort("updated_at", -1).skip((page - 1) * page_size).limit(page_size)
    return [_session_out(d) for d in cursor], total


def get_session(db: Database, user_id: str, workspace_id: str, session_id: str, *,
                message_limit: int = 200) -> SessionDetail:
    session = _owned(db, user_id, session_id, workspace_id)
    cursor = db.chat_messages.find({"session_id": session_id}).sort("created_at", 1).limit(message_limit)
    messages = [
        StoredMessage(
            id=str(m["_id"]), role=m["role"], content=m["content"], citations=m.get("citations", []),
            trace=m.get("trace", []), source_used=m.get("source_used"), grounded=m.get("grounded"),
            judge=m.get("judge"), latency_ms=m.get("latency_ms"), created_at=as_utc(m["created_at"]),
        )
        for m in cursor
    ]
    return SessionDetail(**_session_out(session).model_dump(), messages=messages)


def delete_session(db: Database, user_id: str, workspace_id: str, session_id: str) -> None:
    session = _owned(db, user_id, session_id, workspace_id)
    db.chat_messages.delete_many({"session_id": session_id})
    db.chat_sessions.delete_one({"_id": session["_id"]})
