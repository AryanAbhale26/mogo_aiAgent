"""Small data types shared by the agent and the clients (no heavy imports here)."""

from dataclasses import dataclass, field


@dataclass
class KBChunk:
    content: str
    source: str
    page: int | None = None
    metadata: dict = field(default_factory=dict)


@dataclass
class WebResult:
    title: str
    url: str
    content: str


class LLMBusyError(RuntimeError):
    """Gemini is rate-limited or temporarily overloaded; the user should retry shortly."""
