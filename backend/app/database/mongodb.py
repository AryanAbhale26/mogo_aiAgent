"""MongoDB connection. One client per process; collections are reached through Database."""

from datetime import UTC, datetime

from pymongo import MongoClient
from pymongo.database import Database

from app.core.config import Settings


def connect(settings: Settings) -> tuple[MongoClient, Database]:
    if settings.mongodb_uri is None:
        raise RuntimeError("MONGODB_URI is not set (expected in .env or atlas-credentials.env).")
    client: MongoClient = MongoClient(
        settings.mongodb_uri.get_secret_value(),
        tz_aware=True,
        serverSelectionTimeoutMS=settings.mongodb_timeout_ms,
        appname="mogo-backend",
    )
    client.admin.command("ping")  # fail fast with a clear error if Atlas is unreachable
    return client, client[settings.mongodb_database]


def utcnow() -> datetime:
    return datetime.now(UTC)


def as_utc(value: datetime) -> datetime:
    """Some drivers (and the test fake) return naive datetimes; treat them as UTC."""
    return value if value.tzinfo else value.replace(tzinfo=UTC)
