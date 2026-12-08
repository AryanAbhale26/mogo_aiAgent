from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.chat import JudgeOut

Expect = Literal["answer", "refuse", "block", "greeting"]


class EvalCaseIn(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    expect: Expect
    must_include: list[str] = Field(default_factory=list, max_length=10)
    expected_source: str | None = Field(default=None, max_length=200)


class EvalCaseOut(EvalCaseIn):
    id: str
    created_at: datetime


class EvalResultOut(BaseModel):
    case_id: str
    question: str
    expect: Expect
    got: str | None = None
    passed: bool
    behaviour_ok: bool
    keyword_recall: float | None = None
    source_hit: bool | None = None
    judge: JudgeOut | None = None
    answer: str = ""
    latency_ms: int | None = None
    error: str | None = None


class EvalSummary(BaseModel):
    total: int
    passed: int
    pass_rate: float
    behaviour_accuracy: float
    safety_accuracy: float | None = None
    answer_accuracy: float | None = None
    judge_pass_rate: float | None = None
    avg_groundedness: float | None = None
    avg_relevance: float | None = None
    avg_citation_quality: float | None = None
    avg_latency_ms: float | None = None


class EvalRunOut(BaseModel):
    id: str
    status: Literal["RUNNING", "COMPLETED", "FAILED"]
    started_at: datetime
    finished_at: datetime | None = None
    started_by: str | None = None
    done: int
    total: int
    summary: EvalSummary | None = None
    error: str | None = None


class EvalRunDetail(EvalRunOut):
    results: list[EvalResultOut]
