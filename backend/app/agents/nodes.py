"""Graph steps. Same flow as the notebook, with clients passed in so tests can use fakes."""

import logging
import re
from typing import Protocol, TypeVar

from pydantic import BaseModel

from app.agents import prompts
from app.agents.guardrails import (
    SECURITY_RULES,
    evidence_block,
    looks_like_prompt_injection,
    redact_sensitive,
    validate_question,
)
from app.agents.models import KBChunk, WebResult
from app.agents.state import (
    AgentState,
    EvidenceGrade,
    EvidenceItem,
    GroundednessGrade,
    RouteDecision,
    TraceStep,
)

logger = logging.getLogger(__name__)
SchemaT = TypeVar("SchemaT", bound=BaseModel)


class LLM(Protocol):
    def generate_text(self, prompt: str) -> str: ...
    def generate_structured(self, prompt: str, schema: type[SchemaT]) -> SchemaT: ...


class Retriever(Protocol):
    def search(self, query: str, workspace_id: str) -> list[KBChunk]: ...


class WebSearch(Protocol):
    def search(self, query: str) -> list[WebResult]: ...


def step(node: str, outcome: str, detail: str = "") -> list[TraceStep]:
    return [{"node": node, "outcome": outcome, "detail": detail}]


def _kb_evidence(chunks: list[KBChunk]) -> list[EvidenceItem]:
    return [
        {"id": i, "kind": "internal", "title": c.source, "url": c.source if c.source.startswith("http") else None,
         "page": c.page, "content": c.content}
        for i, c in enumerate(chunks, 1)
    ]


def _web_evidence(results: list[WebResult]) -> list[EvidenceItem]:
    return [
        {"id": i, "kind": "web", "title": r.title or r.url, "url": r.url or None, "page": None, "content": r.content}
        for i, r in enumerate(results, 1)
    ]


def render_evidence(items: list[EvidenceItem]) -> str:
    if not items:
        return "<evidence>(no evidence)</evidence>"
    return "\n\n".join(evidence_block(e["id"], e["kind"], e["url"] or e["title"], e["content"]) for e in items)


_CITE_RE = re.compile(r"\[(\d+)\]")


def cited_ids(answer: str) -> set[int]:
    return {int(m) for m in _CITE_RE.findall(answer)}


class AgentNodes:
    def __init__(self, llm: LLM, retriever: Retriever, web: WebSearch, *, max_question_chars: int, max_rewrites: int):
        self.llm = llm
        self.retriever = retriever
        self.web = web
        self.max_question_chars = max_question_chars
        self.max_rewrites = max_rewrites

    # --- guard -------------------------------------------------------------
    def guard_input(self, state: AgentState) -> dict:
        reason = validate_question(state["question"], self.max_question_chars)
        if reason:
            return {"blocked_reason": reason, "trace": step("input_guard", "blocked", reason)}
        return {"blocked_reason": "", "trace": step("input_guard", "ok")}

    def blocked_answer(self, state: AgentState) -> dict:
        return {"answer": prompts.BLOCKED_ANSWER, "source_used": "blocked", "evidence": [],
                "trace": step("final", "blocked")}

    # --- routing -----------------------------------------------------------
    def route_question(self, state: AgentState) -> dict:
        decision = self.llm.generate_structured(prompts.ROUTER.format(question=state["question"]), RouteDecision)
        return {"route": decision.route, "trace": step("router", decision.route)}

    # --- private KB --------------------------------------------------------
    def retrieve_kb(self, state: AgentState) -> dict:
        chunks = self.retriever.search(state["current_query"], state["workspace_id"])
        safe = [c for c in chunks if not looks_like_prompt_injection(c.content)]
        dropped = len(chunks) - len(safe)
        return {"kb_chunks": safe,
                "trace": step("retrieve_kb", f"{len(safe)} chunks", f"{dropped} dropped as unsafe" if dropped else "")}

    def grade_kb(self, state: AgentState) -> dict:
        evidence = _kb_evidence(state["kb_chunks"])
        if not evidence:
            return {"kb_grade": "weak", "trace": step("grade_kb", "weak", "no usable chunks")}
        grade = self.llm.generate_structured(
            prompts.GRADE_EVIDENCE.format(rules=SECURITY_RULES, question=state["question"],
                                          source_name="Private knowledge base", evidence=render_evidence(evidence)),
            EvidenceGrade,
        )
        return {"kb_grade": grade.grade, "trace": step("grade_kb", grade.grade)}

    # --- web fallback ------------------------------------------------------
    def search_web(self, state: AgentState) -> dict:
        query = redact_sensitive(state["current_query"])
        results = self.web.search(query)
        safe = [r for r in results if not looks_like_prompt_injection(f"{r.title}\n{r.content}")]
        dropped = len(results) - len(safe)
        return {"web_results": safe,
                "trace": step("search_web", f"{len(safe)} results", f"{dropped} dropped as unsafe" if dropped else "")}

    def grade_web(self, state: AgentState) -> dict:
        evidence = _web_evidence(state["web_results"])
        if not evidence:
            return {"web_grade": "weak", "trace": step("grade_web", "weak", "no usable results")}
        grade = self.llm.generate_structured(
            prompts.GRADE_EVIDENCE.format(rules=SECURITY_RULES, question=state["question"],
                                          source_name="Web search", evidence=render_evidence(evidence)),
            EvidenceGrade,
        )
        return {"web_grade": grade.grade, "trace": step("grade_web", grade.grade)}

    def rewrite_query(self, state: AgentState) -> dict:
        rewritten = self.llm.generate_text(prompts.REWRITE.format(question=state["question"])).strip()
        retry = state["retry_count"] + 1
        return {"current_query": rewritten or state["question"], "retry_count": retry,
                "trace": step("rewrite_query", f"retry {retry}", rewritten)}

    # --- answers -----------------------------------------------------------
    def _generate(self, state: AgentState, evidence: list[EvidenceItem], source_name: str, source_used: str) -> dict:
        answer = self.llm.generate_text(
            prompts.GENERATE.format(rules=SECURITY_RULES, source_name=source_name,
                                    question=state["question"], evidence=render_evidence(evidence))
        )
        return {"answer": answer, "evidence": evidence, "source_used": source_used,
                "trace": step("generate", source_used)}

    def generate_from_kb(self, state: AgentState) -> dict:
        return self._generate(state, _kb_evidence(state["kb_chunks"]), "private knowledge base", "private_kb")

    def generate_from_web(self, state: AgentState) -> dict:
        return self._generate(state, _web_evidence(state["web_results"]), "web search", "web_search")

    def check_groundedness(self, state: AgentState) -> dict:
        verdict = self.llm.generate_structured(
            prompts.GROUNDEDNESS.format(rules=SECURITY_RULES, evidence=render_evidence(state["evidence"]),
                                        answer=state["answer"]),
            GroundednessGrade,
        )
        return {"grounded": verdict.grade, "trace": step("fact_check", verdict.grade)}

    def direct_answer(self, state: AgentState) -> dict:
        answer = self.llm.generate_text(prompts.DIRECT.format(question=state["question"]))
        return {"answer": answer, "source_used": "direct", "evidence": [], "trace": step("final", "direct")}

    def answer_insufficient(self, state: AgentState) -> dict:
        return {"answer": prompts.INSUFFICIENT_ANSWER, "source_used": "insufficient_evidence", "evidence": [],
                "trace": step("final", "insufficient_evidence")}

    # --- decisions (edges) -------------------------------------------------
    @staticmethod
    def after_guard(state: AgentState) -> str:
        return "blocked_answer" if state["blocked_reason"] else "route_question"

    @staticmethod
    def after_router(state: AgentState) -> str:
        return "retrieve_kb" if state["route"] == "kb" else "direct_answer"

    @staticmethod
    def after_grade_kb(state: AgentState) -> str:
        return "generate_from_kb" if state["kb_grade"] == "good" else "search_web"

    def after_grade_web(self, state: AgentState) -> str:
        if state["web_grade"] == "good":
            return "generate_from_web"
        if state["retry_count"] < self.max_rewrites:
            return "rewrite_query"
        return "answer_insufficient"

    @staticmethod
    def after_fact_check(state: AgentState) -> str:
        return "finish" if state["grounded"] == "grounded" else "answer_insufficient"
