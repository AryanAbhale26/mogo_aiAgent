"""Create indexes at startup. create_index is idempotent, so running it every start is safe."""

from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database


def ensure_indexes(db: Database) -> None:
    db.users.create_index([("email", ASCENDING)], unique=True, name="email_unique")
    db.users.create_index([("role", ASCENDING), ("is_active", ASCENDING)], name="role_active")
    db.users.create_index([("workspace_id", ASCENDING), ("created_at", DESCENDING)], name="workspace_recent")

    db.workspaces.create_index([("slug", ASCENDING)], unique=True, name="slug_unique")

    # Expired refresh tokens are removed automatically by MongoDB (TTL index).
    db.refresh_tokens.create_index([("token_hash", ASCENDING)], unique=True, name="token_hash_unique")
    db.refresh_tokens.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0, name="expires_ttl")
    db.refresh_tokens.create_index([("user_id", ASCENDING)], name="user")

    # "Forgot password" links: one-time, removed automatically once expired.
    db.password_reset_tokens.create_index([("token_hash", ASCENDING)], unique=True, name="token_hash_unique")
    db.password_reset_tokens.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0, name="expires_ttl")
    db.password_reset_tokens.create_index([("user_id", ASCENDING)], name="user")

    # "Reset demo" links from the owner's email: one-time, removed automatically once expired.
    db.demo_reset_tokens.create_index([("token_hash", ASCENDING)], unique=True, name="token_hash_unique")
    db.demo_reset_tokens.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0, name="expires_ttl")
    db.demo_reset_tokens.create_index([("user_id", ASCENDING)], name="user")

    db.chat_sessions.create_index([("user_id", ASCENDING), ("updated_at", DESCENDING)], name="user_recent")
    db.chat_sessions.create_index([("user_id", ASCENDING), ("workspace_id", ASCENDING), ("updated_at", DESCENDING)],
                                  name="user_workspace_recent")
    db.chat_messages.create_index([("session_id", ASCENDING), ("created_at", ASCENDING)], name="session_order")

    db.audit_logs.create_index([("timestamp", DESCENDING)], name="recent")
    db.audit_logs.create_index([("workspace_id", ASCENDING), ("timestamp", DESCENDING)], name="workspace_recent")
    db.audit_logs.create_index([("actor_id", ASCENDING), ("timestamp", DESCENDING)], name="actor_recent")
    db.audit_logs.create_index([("action", ASCENDING), ("timestamp", DESCENDING)], name="action_recent")

    # Documents and ingestion.
    db.documents.create_index([("status", ASCENDING), ("created_at", DESCENDING)], name="status_recent")
    db.documents.create_index([("created_at", DESCENDING)], name="recent")
    db.documents.create_index([("checksum", ASCENDING)], name="checksum")
    db.documents.create_index([("workspace_id", ASCENDING), ("created_at", DESCENDING)], name="workspace_recent")
    db.ingestion_jobs.create_index([("workspace_id", ASCENDING), ("created_at", DESCENDING)],
                                   name="workspace_recent")
    db.document_versions.create_index([("document_id", ASCENDING), ("version_number", DESCENDING)],
                                      unique=True, name="document_version_unique")
    db.document_chunks.create_index([("document_id", ASCENDING), ("version_number", ASCENDING),
                                     ("chunk_index", ASCENDING)], name="document_version_chunk")
    db.ingestion_jobs.create_index([("document_id", ASCENDING), ("created_at", DESCENDING)], name="document_jobs")
    db.ingestion_jobs.create_index([("status", ASCENDING), ("created_at", DESCENDING)], name="status_recent")
    db.ingestion_jobs.create_index([("created_at", DESCENDING)], name="recent")

    db.eval_cases.create_index([("workspace_id", ASCENDING), ("created_at", ASCENDING)], name="workspace_order")
    db.eval_runs.create_index([("workspace_id", ASCENDING), ("started_at", DESCENDING)], name="workspace_recent")
