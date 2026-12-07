from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    # Hard upper bound; the input guard applies the configured (smaller) limit.
    question: str = Field(min_length=1, max_length=8000)


class Citation(BaseModel):
    id: int
    kind: Literal["internal", "web"]
    title: str
    url: str | None = None
    page: int | None = None
    snippet: str


class TraceStepOut(BaseModel):
    node: str
    outcome: str
    detail: str = ""


SourceUsed = Literal["private_kb", "web_search", "direct", "blocked", "insufficient_evidence"]


class ChatResponse(BaseModel):
    answer: str
    source_used: SourceUsed
    citations: list[Citation]
    trace: list[TraceStepOut]
    grounded: Literal["grounded", "not_grounded"] | None = None
    rewrites: int = 0
    latency_ms: int
