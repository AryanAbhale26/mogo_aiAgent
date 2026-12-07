"""Gemini embeddings for documents and questions (the only embedding provider)."""

import logging
import math
import re
import threading
import time
from collections import deque

from google import genai
from google.genai import types

from app.agents.models import LLMBusyError
from app.core.config import Settings
from app.integrations.gemini import _is_busy

logger = logging.getLogger(__name__)

BATCH_SIZE = 50  # texts per request
MAX_ATTEMPTS = 5  # bounded retries when Gemini is rate-limited
DEFAULT_WAIT_SECONDS = 30
MAX_WAIT_SECONDS = 65


def _retry_after(exc: Exception) -> float:
    """Gemini says how long to wait ("retry in 6.3s"); fall back to a safe default."""
    match = re.search(r"retry in ([\d.]+)s", str(exc), re.IGNORECASE)
    seconds = float(match.group(1)) + 1 if match else DEFAULT_WAIT_SECONDS
    return min(seconds, MAX_WAIT_SECONDS)


class _MinuteBudget:
    """Keeps us under a per-minute limit. Gemini counts every text in a batch as one request."""

    def __init__(self, per_minute: int):
        self.per_minute = max(1, per_minute)
        self._sent: deque[tuple[float, int]] = deque()
        self._lock = threading.Lock()

    def take(self, count: int) -> None:
        while True:
            with self._lock:
                now = time.monotonic()
                while self._sent and now - self._sent[0][0] >= 60:
                    self._sent.popleft()
                used = sum(n for _, n in self._sent)
                if used + count <= self.per_minute or not self._sent:
                    self._sent.append((now, count))
                    return
                wait = 60 - (now - self._sent[0][0]) + 0.5
            logger.info("Pacing Gemini embeddings: waiting %.0fs to stay under the per-minute limit", wait)
            time.sleep(wait)


def _normalize(values: list[float]) -> list[float]:
    # Gemini only normalizes full-size (3072) vectors; smaller ones must be scaled to length 1.
    norm = math.sqrt(sum(v * v for v in values)) or 1.0
    return [v / norm for v in values]


class GeminiEmbedder:
    def __init__(self, settings: Settings):
        if settings.gemini_api_key is None:
            raise RuntimeError("GEMINI_API_KEY is not set.")
        self._client = genai.Client(
            api_key=settings.gemini_api_key.get_secret_value(),
            http_options=types.HttpOptions(timeout=int(settings.gemini_timeout_seconds * 1000)),
        )
        self._model = settings.gemini_embedding_model
        self._dimensions = settings.embedding_dimensions
        self._budget = _MinuteBudget(settings.embedding_requests_per_minute)
        self._batch_size = min(BATCH_SIZE, self._budget.per_minute)

    def _embed(self, texts: list[str], task_type: str) -> list[list[float]]:
        vectors: list[list[float]] = []
        config = types.EmbedContentConfig(task_type=task_type, output_dimensionality=self._dimensions)
        for start in range(0, len(texts), self._batch_size):
            batch = texts[start : start + self._batch_size]
            for attempt in range(1, MAX_ATTEMPTS + 1):
                self._budget.take(len(batch))
                try:
                    result = self._client.models.embed_content(model=self._model, contents=batch, config=config)
                    break
                except Exception as exc:
                    if not _is_busy(exc):
                        raise
                    if attempt == MAX_ATTEMPTS:
                        raise LLMBusyError("Gemini embeddings are rate-limited. Try again in a minute.") from exc
                    wait = _retry_after(exc)
                    logger.warning("Gemini embeddings busy, retrying in %ss (attempt %s)", wait, attempt)
                    time.sleep(wait)
            embeddings = result.embeddings or []
            if len(embeddings) != len(batch):
                raise RuntimeError("Gemini returned a different number of embeddings than texts sent.")
            vectors.extend(_normalize(list(e.values or [])) for e in embeddings)
        return vectors

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._embed(texts, "RETRIEVAL_DOCUMENT")

    def embed_query(self, text: str) -> list[float]:
        return self._embed([text], "RETRIEVAL_QUERY")[0]
