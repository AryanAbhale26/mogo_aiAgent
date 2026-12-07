"""Thin wrapper around Gemini so the agent code never talks to the SDK directly."""

from typing import TypeVar

from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel

from app.agents.models import LLMBusyError
from app.core.config import Settings

SchemaT = TypeVar("SchemaT", bound=BaseModel)


_BUSY_MARKERS = ("RateLimit", "RESOURCE_EXHAUSTED", "429", "UNAVAILABLE", "503")


def _is_busy(exc: Exception) -> bool:
    """Quota used up (429) or model overloaded (503): both mean "try again shortly"."""
    text = f"{type(exc).__name__} {exc}"
    return any(marker in text for marker in _BUSY_MARKERS)


class GeminiClient:
    def __init__(self, settings: Settings):
        if settings.gemini_api_key is None:
            raise RuntimeError("GEMINI_API_KEY is not set.")
        self._llm = ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.gemini_api_key.get_secret_value(),
            timeout=settings.gemini_timeout_seconds,
            max_retries=settings.gemini_max_retries,
        )

    def generate_text(self, prompt: str) -> str:
        try:
            return self._llm.invoke(prompt).text
        except Exception as exc:
            if _is_busy(exc):
                raise LLMBusyError("Gemini is busy.") from exc
            raise

    def generate_structured(self, prompt: str, schema: type[SchemaT]) -> SchemaT:
        try:
            return self._llm.with_structured_output(schema, method="json_schema").invoke(prompt)
        except Exception as exc:
            if _is_busy(exc):
                raise LLMBusyError("Gemini is busy.") from exc
            raise
