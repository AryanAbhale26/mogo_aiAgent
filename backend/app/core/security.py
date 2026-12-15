"""Passwords and login tokens."""

import hashlib
import logging
import secrets
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app.core.config import Settings

logger = logging.getLogger(__name__)
ALGORITHM = "HS256"
_fallback_secret: str | None = None


def jwt_secret(settings: Settings) -> str:
    """The signing key. Production must set JWT_SECRET_KEY; development gets a random one per run."""
    global _fallback_secret
    if settings.jwt_secret_key is not None:
        return settings.jwt_secret_key.get_secret_value()
    if settings.is_production:
        raise RuntimeError("JWT_SECRET_KEY must be set in production.")
    if _fallback_secret is None:
        _fallback_secret = secrets.token_urlsafe(48)
        logger.warning("JWT_SECRET_KEY is not set: using a temporary key. Everyone is signed out on restart.")
    return _fallback_secret


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


# Used when the email is unknown, so a wrong email takes as long as a wrong password.
DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(16))


def new_visit_id() -> str:
    """One id per sign-in. The shared demo account uses it to keep each visitor's chats private."""
    return secrets.token_hex(8)


def create_access_token(settings: Settings, *, user_id: str, role: str, visit: str | None = None) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": user_id,
        "role": role,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_access_token_expire_minutes),
    }
    if visit:
        payload["visit"] = visit
    return jwt.encode(payload, jwt_secret(settings), algorithm=ALGORITHM)


def decode_access_token(settings: Settings, token: str) -> dict:
    """Raises jwt.PyJWTError if the token is invalid or expired."""
    payload = jwt.decode(token, jwt_secret(settings), algorithms=[ALGORITHM])
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("not an access token")
    return payload


def new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_token(token: str) -> str:
    """Refresh tokens are stored only as a hash, so a database leak does not leak sessions."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
