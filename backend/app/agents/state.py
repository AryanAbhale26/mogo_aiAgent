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


class AgentState(TypedDict):
    question: str
    workspace_id: str  # whose knowledge base to search
    current_query: str
    blocked_reason: str
    route: str
    kb_chunks: list[KBChunk]
    web_results: list[WebResult]
    kb_grade: str
    web_grade: str
    retry_count: int
    evidence: list[EvidenceItem]
    answer: str
    grounded: str
    source_used: str
    # Each node adds steps; operator.add joins the lists.
    trace: Annotated[list[TraceStep], operator.add]


def new_state(question: str, workspace_id: str = "") -> AgentState:
    return {
        "question": question,
        "workspace_id": workspace_id,
        "current_query": question,
        "blocked_reason": "",
        "route": "",
        "kb_chunks": [],
        "web_results": [],
        "kb_grade": "",
        "web_grade": "",
        "retry_count": 0,
        "evidence": [],
        "answer": "",
        "grounded": "",
        "source_used": "",
        "trace": [],
    }


class RouteDecision(BaseModel):
    route: Literal["kb", "direct"] = Field(
        description="kb for any factual, explanatory or how-to question; direct only for greetings or thanks."
    )


class EvidenceGrade(BaseModel):
    grade: Literal["good", "weak"] = Field(
        description="good means the evidence can answer the question; weak means it cannot."
    )


class GroundednessGrade(BaseModel):
    grade: Literal["grounded", "not_grounded"] = Field(
        description="grounded means every factual claim in the answer is supported by the evidence."
    )
