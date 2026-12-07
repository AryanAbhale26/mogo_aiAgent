import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status

from app.core.config import get_settings
from app.services.chat_service import ChatService


def get_chat_service(request: Request) -> ChatService:
    service = getattr(request.app.state, "chat_service", None)
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The assistant is not ready. Check the backend logs and /ready for which setting is missing.",
        )
    return service


class RateLimiter:
    """Small in-memory limit per client IP, to protect the Gemini free-tier quota."""

    def __init__(self, per_minute: int):
        self.per_minute = per_minute
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] > 60:
                hits.popleft()
            if len(hits) >= self.per_minute:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many questions in a minute. Wait a moment and ask again.",
                )
            hits.append(now)


_limiter = RateLimiter(get_settings().chat_rate_limit_per_minute)


def rate_limit(request: Request) -> None:
    _limiter.check(request.client.host if request.client else "unknown")
