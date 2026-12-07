"""Fake Gemini / Pinecone / Tavily so tests run offline and free."""

from collections import defaultdict, deque

from app.agents.models import KBChunk, WebResult
from app.agents.state import EvidenceGrade, GroundednessGrade, RouteDecision


class FakeLLM:
    """Returns scripted answers. Each structured schema has its own queue of replies."""

    def __init__(self, *, route="kb", kb_grades=("good",), web_grades=("good",), grounded=("grounded",),
                 answer="Restart the VPN client [1].", rewrite="better query"):
        self.route = route
        self.queues = {
            "kb": deque(kb_grades),
            "web": deque(web_grades),
            GroundednessGrade: deque(grounded),
        }
        self.answer = answer
        self.rewrite = rewrite
        self.calls: dict[str, int] = defaultdict(int)
        self.prompts: list[str] = []

    def generate_structured(self, prompt, schema):
        self.prompts.append(prompt)
        self.calls[schema.__name__] += 1
        if schema is RouteDecision:
            return RouteDecision(route=self.route)
        if schema is EvidenceGrade:
            key = "web" if "Web search evidence" in prompt else "kb"
            return EvidenceGrade(grade=self._next(key))
        if schema is GroundednessGrade:
            return GroundednessGrade(grade=self._next(GroundednessGrade))
        raise AssertionError(f"unexpected schema {schema}")

    def _next(self, key):
        """Pop scripted replies in order; once only one is left, keep repeating it."""
        queue = self.queues[key]
        return queue.popleft() if len(queue) > 1 else queue[0]

    def generate_text(self, prompt):
        self.prompts.append(prompt)
        if prompt.startswith("Rewrite the question"):
            self.calls["rewrite"] += 1
            return self.rewrite
        self.calls["text"] += 1
        return self.answer


class FakeRetriever:
    def __init__(self, chunks=None):
        self.chunks = chunks if chunks is not None else [
            KBChunk(content="To fix VPN errors, restart the client.", source="it-policy.pdf", page=3),
            KBChunk(content="VPN access needs MFA.", source="vpn-guide.txt"),
        ]
        self.queries: list[str] = []

    def search(self, query):
        self.queries.append(query)
        return list(self.chunks)


class FakeWeb:
    def __init__(self, results=None):
        self.results = results if results is not None else [
            WebResult(title="VPN troubleshooting", url="https://example.com/vpn", content="Restart the VPN client."),
        ]
        self.queries: list[str] = []

    def search(self, query):
        self.queries.append(query)
        return list(self.results)
