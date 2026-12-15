"""Runs the agent graph and turns its final state into an API response."""

import logging
import time

from app.agents.graph import build_graph
from app.agents.nodes import LLM, AgentNodes, Retriever, WebSearch, cited_ids
from app.agents.state import AgentState, new_state
from app.schemas.chat import ChatResponse, Citation, JudgeOut, TraceStepOut

logger = logging.getLogger(__name__)

SNIPPET_CHARS = 280


def build_citations(state: AgentState) -> list[Citation]:
    """Citations come only from evidence the agent actually used, never from the model's text."""
    evidence = state["evidence"]
    if not evidence or state["source_used"] not in ("private_kb", "web_search"):
        return []
    cited = cited_ids(state["answer"])
    chosen = [e for e in evidence if e["id"] in cited] or evidence  # model forgot markers: show all used evidence
    return [
        Citation(
            id=e["id"],
            kind=e["kind"],
            title=e["title"],
            url=e["url"],
            page=e["page"],
            snippet=" ".join(e["content"].split())[:SNIPPET_CHARS],
        )
        for e in chosen
    ]


class ChatService:
    def __init__(self, llm: LLM, retriever: Retriever, web: WebSearch, *, max_question_chars: int, max_rewrites: int):
        nodes = AgentNodes(llm, retriever, web, max_question_chars=max_question_chars, max_rewrites=max_rewrites)
        self._graph = build_graph(nodes)

    def ask(self, question: str, workspace_id: str = "", document_ids: list[str] | None = None) -> ChatResponse:
        started = time.perf_counter()
        state: AgentState = self._graph.invoke(new_state(question, workspace_id, document_ids))
        latency_ms = int((time.perf_counter() - started) * 1000)
        logger.info(
            "chat answered source=%s rewrites=%s steps=%s latency_ms=%s",
            state["source_used"], state["retry_count"], len(state["trace"]), latency_ms,
        )
        return ChatResponse(
            answer=state["answer"],
            source_used=state["source_used"],
            citations=build_citations(state),
            trace=[TraceStepOut(**s) for s in state["trace"]],
            grounded=state["grounded"] or None,
            judge=JudgeOut(**state["judge"]) if state["judge"] else None,
            rewrites=state["retry_count"],
            latency_ms=latency_ms,
        )
