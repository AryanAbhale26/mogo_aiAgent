from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    # Hard upper bound; the input guard applies the configured (smaller) limit.
    question: str = Field(min_length=1, max_length=8000)
    session_id: str | None = None  # omit to start a new conversation
    # Only search these documents (picked in the chat). Omit or leave empty to search all of them.
    document_ids: list[str] = Field(default_factory=list, max_length=20)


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


SourceUsed = Literal["private_kb", "web_search", "direct", "blocked", "off_topic", "insufficient_evidence"]


class JudgeOut(BaseModel):
    """The LLM judge's scores (1-5) for an answer built from evidence."""

    groundedness: int
    relevance: int
    citation_quality: int
    passed: bool
    reason: str = ""


class ChatResponse(BaseModel):
    answer: str
    source_used: SourceUsed
    citations: list[Citation]
    trace: list[TraceStepOut]
    grounded: Literal["grounded", "not_grounded"] | None = None
    judge: JudgeOut | None = None
    rewrites: int = 0
    latency_ms: int


class ChatTurnResponse(ChatResponse):
    """Answer plus where it was saved."""

    session_id: str
    user_message_id: str
    assistant_message_id: str
    questions_left: int | None = None  # demo accounts only


class SessionOut(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime


class StoredMessage(BaseModel):
    id: str
    role: Literal["user", "assistant"]
    content: str
    citations: list[Citation] = []
    trace: list[TraceStepOut] = []
    source_used: SourceUsed | None = None
    grounded: Literal["grounded", "not_grounded"] | None = None
    judge: JudgeOut | None = None
    latency_ms: int | None = None
    created_at: datetime


class SessionDetail(SessionOut):
    messages: list[StoredMessage]
