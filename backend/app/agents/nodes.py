"""Graph steps. Same flow as the notebook, with clients passed in so tests can use fakes."""

import logging
import re
from typing import Protocol, TypeVar

from pydantic import BaseModel

from app.agents import prompts
from app.agents.guardrails import (
    SECURITY_RULES,
    evidence_block,
    guard_output,
    looks_like_prompt_injection,
    redact_sensitive,
    validate_question,
)
from app.agents.models import KBChunk, WebResult
from app.agents.state import (
    JUDGE_PASS_SCORE,
    AgentState,
    EvidenceGrade,
    EvidenceItem,
    JudgeResult,
    JudgeVerdict,
    TopicDecision,
    TraceStep,
)

logger = logging.getLogger(__name__)
SchemaT = TypeVar("SchemaT", bound=BaseModel)


class LLM(Protocol):
    def generate_text(self, prompt: str) -> str: ...
    def generate_structured(self, prompt: str, schema: type[SchemaT]) -> SchemaT: ...


class Retriever(Protocol):
    def search(self, query: str, workspace_id: str, document_ids: list[str] | None = None) -> list[KBChunk]: ...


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

    # --- topic guardrail ---------------------------------------------------
    def guard_topic(self, state: AgentState) -> dict:
        """Only work questions go any further; nothing off-topic ever reaches search or the web."""
        decision = self.llm.generate_structured(
            prompts.TOPIC_GUARD.format(rules=SECURITY_RULES, question=state["question"]), TopicDecision
        )
        return {"topic": decision.category, "trace": step("topic_guard", decision.category, decision.reason[:200])}

    def off_topic_answer(self, state: AgentState) -> dict:
        return {"answer": prompts.OFF_TOPIC_ANSWER, "source_used": "off_topic", "evidence": [],
                "trace": step("final", "off_topic")}

    # --- private KB --------------------------------------------------------
    def retrieve_kb(self, state: AgentState) -> dict:
        chunks = self.retriever.search(state["current_query"], state["workspace_id"], state.get("document_ids") or None)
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
        if state.get("document_ids"):
            # The user picked documents to search: never answer from the web instead.
            return {"web_results": [], "trace": step("search_web", "skipped", "only the chosen documents are searched")}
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

    def judge_answer(self, state: AgentState) -> dict:
        """LLM judge: scores the answer; anything below the bar is withheld."""
        verdict = self.llm.generate_structured(
            prompts.JUDGE.format(rules=SECURITY_RULES, question=state["question"],
                                 evidence=render_evidence(state["evidence"]), answer=state["answer"]),
            JudgeVerdict,
        )
        passed = verdict.groundedness >= JUDGE_PASS_SCORE and verdict.relevance >= JUDGE_PASS_SCORE
        judge: JudgeResult = {"groundedness": verdict.groundedness, "relevance": verdict.relevance,
                              "citation_quality": verdict.citation_quality, "passed": passed,
                              "reason": verdict.reason[:300]}
        scores = (f"grounded {verdict.groundedness}/5 · relevant {verdict.relevance}/5 · "
                  f"citations {verdict.citation_quality}/5")
        return {"judge": judge, "grounded": "grounded" if passed else "not_grounded",
                "trace": step("judge", "passed" if passed else "failed", scores)}

    def guard_answer(self, state: AgentState) -> dict:
        """Output guardrail: hide secrets, drop fake citations, never show leaked instructions."""
        clean, notes, leaked = guard_output(state["answer"], {e["id"] for e in state["evidence"]})
        if leaked:
            return {"answer": prompts.BLOCKED_ANSWER, "source_used": "blocked", "evidence": [],
                    "trace": step("output_guard", "blocked", "; ".join(notes))}
        return {"answer": clean, "trace": step("output_guard", "cleaned" if notes else "ok", "; ".join(notes))}

    def direct_answer(self, state: AgentState) -> dict:
        answer = self.llm.generate_text(prompts.DIRECT.format(question=state["question"]))
        return {"answer": answer, "source_used": "direct", "evidence": [], "trace": step("final", "direct")}

    def answer_insufficient(self, state: AgentState) -> dict:
        chosen = bool(state.get("document_ids"))
        answer = prompts.INSUFFICIENT_IN_CHOSEN_DOCS if chosen else prompts.INSUFFICIENT_ANSWER
        return {"answer": answer, "source_used": "insufficient_evidence", "evidence": [],
                "trace": step("final", "insufficient_evidence", "not in the chosen documents" if chosen else "")}

    # --- decisions (edges) -------------------------------------------------
    @staticmethod
    def after_guard(state: AgentState) -> str:
        return "blocked_answer" if state["blocked_reason"] else "guard_topic"

    @staticmethod
    def after_topic(state: AgentState) -> str:
        return {"company": "retrieve_kb", "greeting": "direct_answer", "unsafe": "blocked_answer"}.get(
            state["topic"], "off_topic_answer")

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
    def after_judge(state: AgentState) -> str:
        return "guard_answer" if state["judge"] and state["judge"]["passed"] else "answer_insufficient"
