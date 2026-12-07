"""Create indexes at startup. create_index is idempotent, so running it every start is safe."""

from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database


def ensure_indexes(db: Database) -> None:
    db.users.create_index([("email", ASCENDING)], unique=True, name="email_unique")
    db.users.create_index([("role", ASCENDING), ("is_active", ASCENDING)], name="role_active")

    # Expired refresh tokens are removed automatically by MongoDB (TTL index).
    db.refresh_tokens.create_index([("token_hash", ASCENDING)], unique=True, name="token_hash_unique")
    db.refresh_tokens.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0, name="expires_ttl")
    db.refresh_tokens.create_index([("user_id", ASCENDING)], name="user")

    db.chat_sessions.create_index([("user_id", ASCENDING), ("updated_at", DESCENDING)], name="user_recent")
    db.chat_messages.create_index([("session_id", ASCENDING), ("created_at", ASCENDING)], name="session_order")

    db.audit_logs.create_index([("timestamp", DESCENDING)], name="recent")
    db.audit_logs.create_index([("actor_id", ASCENDING), ("timestamp", DESCENDING)], name="actor_recent")
    db.audit_logs.create_index([("action", ASCENDING), ("timestamp", DESCENDING)], name="action_recent")

    # Ready for the document-ingestion step.
    db.documents.create_index([("status", ASCENDING), ("created_at", DESCENDING)], name="status_recent")
    db.documents.create_index([("checksum", ASCENDING)], name="checksum")
    db.ingestion_jobs.create_index([("document_id", ASCENDING), ("started_at", DESCENDING)], name="document_recent")
