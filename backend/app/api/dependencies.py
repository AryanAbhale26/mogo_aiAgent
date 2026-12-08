"""Shared request helpers: database, signed-in user, role checks and rate limits."""

import threading
import time
from collections import defaultdict, deque
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo.database import Database

from app.core.config import Settings, get_settings
from app.core.security import decode_access_token
from app.services import user_service, workspace_service
from app.services.chat_service import ChatService
from app.vectorstore.pinecone_client import KnowledgeBase

bearer = HTTPBearer(auto_error=False)


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_db(request: Request) -> Database:
    db = getattr(request.app.state, "db", None)
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The database is not connected. Check MONGODB_URI and /ready.",
        )
    return db


def get_chat_service(request: Request) -> ChatService:
    service = getattr(request.app.state, "chat_service", None)
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The assistant is not ready. Check the backend logs and /ready for which setting is missing.",
        )
    return service


def get_knowledge_base(request: Request) -> KnowledgeBase:
    kb = getattr(request.app.state, "knowledge_base", None)
    if kb is None:
        reason = getattr(request.app.state, "startup_errors", {}).get("knowledge_base", "not configured")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"The document knowledge base is not ready ({reason}).",
        )
    return kb


KB = Annotated[KnowledgeBase, Depends(get_knowledge_base)]
DB = Annotated[Database, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_app_settings)]

_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Sign in to continue.",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(
    db: DB,
    settings: AppSettings,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> dict:
    """Checks the token AND the database on every request, so deactivation and role changes apply at once."""
    if credentials is None:
        raise _UNAUTHORIZED
    try:
        payload = decode_access_token(settings, credentials.credentials)
    except jwt.PyJWTError:
        raise _UNAUTHORIZED from None
    user = user_service.get_by_id(db, str(payload.get("sub", "")))
    if user is None or not user["is_active"]:
        raise _UNAUTHORIZED
    if user["role"] != "SUPERADMIN":
        workspace = workspace_service.get(db, user.get("workspace_id"))
        if workspace is None or not workspace["is_active"]:
            raise _UNAUTHORIZED  # a suspended company is signed out everywhere
    return user


CurrentUser = Annotated[dict, Depends(get_current_user)]


def require_company_member(user: CurrentUser) -> dict:
    """Admins and employees of a company. The SUPERADMIN has no company, so no chat or company data."""
    if user["role"] not in ("ADMIN", "EMPLOYEE"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Company accounts only.")
    return user


CompanyUser = Annotated[dict, Depends(require_company_member)]


def require_admin(user: CurrentUser) -> dict:
    """A company admin (never the SUPERADMIN: Mogo staff can't read a customer's documents or users)."""
    if user["role"] != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrators only.")
    return user


AdminUser = Annotated[dict, Depends(require_admin)]


def require_superadmin(user: CurrentUser) -> dict:
    """Mogo's own operator, who creates companies and their admins."""
    if user["role"] != "SUPERADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Super admin only.")
    return user


SuperAdmin = Annotated[dict, Depends(require_superadmin)]


class RateLimiter:
    """Small in-memory limit per key (user id or IP). Resets when the server restarts."""

    def __init__(self, per_minute: int, message: str):
        self.per_minute = per_minute
        self.message = message
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] > 60:
                hits.popleft()
            if len(hits) >= self.per_minute:
                raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=self.message)
            hits.append(now)


chat_limiter = RateLimiter(get_settings().chat_rate_limit_per_minute,
                           "Too many questions in a minute. Wait a moment and ask again.")
login_limiter = RateLimiter(get_settings().login_rate_limit_per_minute,
                            "Too many sign-in attempts. Wait a minute and try again.")


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def chat_rate_limit(user: CurrentUser) -> None:
    chat_limiter.check(str(user["_id"]))


def login_rate_limit(request: Request) -> None:
    login_limiter.check(client_ip(request))
