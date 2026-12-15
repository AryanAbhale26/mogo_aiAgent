"""Shared request helpers: database, signed-in user, role checks and rate limits."""

import threading
import time
from collections import defaultdict, deque
from typing import Annotated

import jwt
from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo.database import Database

from app.core.config import Settings, get_settings
from app.core.security import decode_access_token
from app.integrations.email_client import Mailer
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


def get_mailer(request: Request) -> Mailer:
    return request.app.state.mailer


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
    company: Annotated[str | None, Header(alias="X-Workspace-Id")] = None,
) -> dict:
    """Checks the token AND the database on every request, so deactivation and role changes apply at once.

    The SUPERADMIN can work inside any company: the screens send the chosen company in the
    X-Workspace-Id header, and for that request the super admin acts in that workspace.
    Everyone else is always pinned to their own company; the header is ignored for them.
    """
    if credentials is None:
        raise _UNAUTHORIZED
    try:
        payload = decode_access_token(settings, credentials.credentials)
    except jwt.PyJWTError:
        raise _UNAUTHORIZED from None
    user = user_service.get_by_id(db, str(payload.get("sub", "")))
    if user is None or not user["is_active"]:
        raise _UNAUTHORIZED
    if user["role"] == "SUPERADMIN":
        if not company:
            return user
        if workspace_service.get(db, company) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found.")
        return {**user, "workspace_id": company}  # a copy for this request; the stored account is unchanged
    workspace = workspace_service.get(db, user.get("workspace_id"))
    if workspace is None or not workspace["is_active"]:
        raise _UNAUTHORIZED  # a suspended company is signed out everywhere
    return {**user, "visit": payload.get("visit")}  # a copy for this request: which sign-in this is


CurrentUser = Annotated[dict, Depends(get_current_user)]


def chat_owner(user: dict) -> str:
    """Who owns a conversation. Normally the account; for the shared public demo account, this one
    sign-in, so each demo visitor only sees their own chats and never earlier visitors'."""
    user_id = str(user["_id"])
    if user.get("is_demo") and user.get("visit"):
        return f"{user_id}:{user['visit']}"
    return user_id


_PICK_COMPANY = HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                              detail="Choose a company first (super admin).")


def _superadmin_in_company(user: dict) -> bool:
    if user["role"] != "SUPERADMIN":
        return False
    if not user.get("workspace_id"):
        raise _PICK_COMPANY
    return True


def require_company_member(user: CurrentUser) -> dict:
    """Admins and employees of a company, or the SUPERADMIN working inside a chosen company."""
    if user["role"] not in ("ADMIN", "EMPLOYEE") and not _superadmin_in_company(user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Company accounts only.")
    return user


CompanyUser = Annotated[dict, Depends(require_company_member)]


def require_admin(user: CurrentUser) -> dict:
    """A company admin, or the SUPERADMIN, who has every admin power inside whichever company they choose."""
    if user["role"] != "ADMIN" and not _superadmin_in_company(user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrators only.")
    return user


AdminUser = Annotated[dict, Depends(require_admin)]


def require_full_admin(admin: AdminUser) -> dict:
    """Admin pages the public demo account must not reach: users, audit log, settings, evals.
    (With public demo credentials, managing users would let anyone create unlimited accounts.)"""
    if admin.get("is_demo"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This isn't available in the demo.")
    return admin


FullAdminUser = Annotated[dict, Depends(require_full_admin)]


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


password_reset_limiter = RateLimiter(get_settings().password_reset_rate_limit_per_minute,
                                     "Too many password reset attempts. Wait a minute and try again.")


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def chat_rate_limit(user: CurrentUser) -> None:
    chat_limiter.check(str(user["_id"]))


def login_rate_limit(request: Request) -> None:
    login_limiter.check(client_ip(request))


def password_reset_rate_limit(request: Request) -> None:
    password_reset_limiter.check(client_ip(request))
