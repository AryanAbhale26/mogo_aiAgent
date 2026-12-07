"""Gemini embeddings for documents and questions (the only embedding provider)."""

import logging
import math
import time

from google import genai
from google.genai import types

from app.agents.models import LLMBusyError
from app.core.config import Settings
from app.integrations.gemini import _is_busy

logger = logging.getLogger(__name__)

BATCH_SIZE = 50  # texts per request
MAX_ATTEMPTS = 4  # bounded retries when Gemini is rate-limited
BACKOFF_SECONDS = 5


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

    def _embed(self, texts: list[str], task_type: str) -> list[list[float]]:
        vectors: list[list[float]] = []
        config = types.EmbedContentConfig(task_type=task_type, output_dimensionality=self._dimensions)
        for start in range(0, len(texts), BATCH_SIZE):
            batch = texts[start : start + BATCH_SIZE]
            for attempt in range(1, MAX_ATTEMPTS + 1):
                try:
                    result = self._client.models.embed_content(model=self._model, contents=batch, config=config)
                    break
                except Exception as exc:
                    if not _is_busy(exc):
                        raise
                    if attempt == MAX_ATTEMPTS:
                        raise LLMBusyError("Gemini embeddings are rate-limited. Try again in a minute.") from exc
                    wait = BACKOFF_SECONDS * 2 ** (attempt - 1)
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
