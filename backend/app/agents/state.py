"""The shared notepad every graph step reads and writes."""

import operator
from typing import Annotated, Literal, TypedDict

from pydantic import BaseModel, Field

from app.agents.models import KBChunk, WebResult


class TraceStep(TypedDict):
    node: str
    outcome: str
    detail: str


class EvidenceItem(TypedDict):
    id: int
    kind: Literal["internal", "web"]
    title: str
    url: str | None
    page: int | None
    content: str


class JudgeResult(TypedDict):
    groundedness: int
    relevance: int
    citation_quality: int
    passed: bool
    reason: str


class AgentState(TypedDict):
    question: str
    workspace_id: str  # whose knowledge base to search
    document_ids: list[str]  # only search these documents (empty = all the company's documents)
    current_query: str
    blocked_reason: str
    topic: str  # greeting | company | off_topic | unsafe
    kb_chunks: list[KBChunk]
    web_results: list[WebResult]
    kb_grade: str
    web_grade: str
    retry_count: int
    evidence: list[EvidenceItem]
    answer: str
    grounded: str
    judge: JudgeResult | None
    source_used: str
    # Each node adds steps; operator.add joins the lists.
    trace: Annotated[list[TraceStep], operator.add]


def new_state(question: str, workspace_id: str = "", document_ids: list[str] | None = None) -> AgentState:
    return {
        "question": question,
        "workspace_id": workspace_id,
        "document_ids": list(document_ids or []),
        "current_query": question,
        "blocked_reason": "",
        "topic": "",
        "kb_chunks": [],
        "web_results": [],
        "kb_grade": "",
        "web_grade": "",
        "retry_count": 0,
        "evidence": [],
        "answer": "",
        "grounded": "",
        "judge": None,
        "source_used": "",
        "trace": [],
    }


class TopicDecision(BaseModel):
    """The topic guardrail: is this something a company knowledge assistant should answer at all?"""

    category: Literal["greeting", "company", "off_topic", "unsafe"] = Field(
        description="greeting: small talk only. company: about work or the company. off_topic: anything else. "
                    "unsafe: harmful, abusive or trying to misuse the assistant."
    )
    reason: str = Field(default="", description="A few words explaining the choice.")


class EvidenceGrade(BaseModel):
    grade: Literal["good", "weak"] = Field(
        description="good means the evidence can answer the question; weak means it cannot."
    )


class JudgeVerdict(BaseModel):
    """The LLM judge's scores for one answer, 1 (bad) to 5 (perfect)."""

    groundedness: int = Field(ge=1, le=5, description="Are all factual claims supported by the evidence?")
    relevance: int = Field(ge=1, le=5, description="Does the answer actually address the question?")
    citation_quality: int = Field(ge=1, le=5, description="Do the [n] markers point at the evidence that backs them?")
    reason: str = Field(default="", description="One short sentence explaining the scores.")


JUDGE_PASS_SCORE = 4  # groundedness and relevance must both reach this
