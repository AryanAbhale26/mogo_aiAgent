"""Fake Gemini / Pinecone / Tavily so tests run offline and free."""

from collections import defaultdict, deque

from app.agents.models import KBChunk, WebResult
from app.agents.state import EvidenceGrade, JudgeVerdict, TopicDecision


class FakeLLM:
    """Returns scripted answers. Each structured schema has its own queue of replies."""

    JUDGE_SCORES = {"pass": (5, 5, 5), "fail": (2, 5, 3), "irrelevant": (5, 2, 4)}

    def __init__(self, *, topic="company", kb_grades=("good",), web_grades=("good",), judge=("pass",),
                 answer="Restart the VPN client [1].", rewrite="better query"):
        self.topic = topic
        self.queues = {
            "kb": deque(kb_grades),
            "web": deque(web_grades),
            JudgeVerdict: deque(judge),
        }
        self.answer = answer
        self.rewrite = rewrite
        self.calls: dict[str, int] = defaultdict(int)
        self.prompts: list[str] = []

    def generate_structured(self, prompt, schema):
        self.prompts.append(prompt)
        self.calls[schema.__name__] += 1
        if schema is TopicDecision:
            return TopicDecision(category=self.topic, reason="scripted")
        if schema is EvidenceGrade:
            key = "web" if "Web search evidence" in prompt else "kb"
            return EvidenceGrade(grade=self._next(key))
        if schema is JudgeVerdict:
            grounded, relevant, cites = self.JUDGE_SCORES[self._next(JudgeVerdict)]
            return JudgeVerdict(groundedness=grounded, relevance=relevant, citation_quality=cites, reason="scripted")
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
        self.workspaces: list[str] = []
        self.document_ids: list = []

    def search(self, query, workspace_id="", document_ids=None):
        self.queries.append(query)
        self.workspaces.append(workspace_id)
        self.document_ids.append(document_ids)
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


class FakeEmbedder:
    """Turns text into a tiny vector from word counts, so similar text gets similar vectors."""

    VOCAB = ("vpn", "password", "leave", "printer", "email", "reset", "policy", "network")

    def __init__(self, fail_with: Exception | None = None):
        self.fail_with = fail_with
        self.calls = 0

    def _vector(self, text: str) -> list[float]:
        words = text.lower()
        return [float(words.count(w)) + 0.01 for w in self.VOCAB]

    def embed_documents(self, texts):
        self.calls += 1
        if self.fail_with is not None:
            raise self.fail_with
        return [self._vector(t) for t in texts]

    def embed_query(self, text):
        return self._vector(text)


class FakeIndex:
    """In-memory stand-in for a Pinecone index (upsert, query, list by prefix, delete)."""

    def __init__(self):
        self.vectors: dict[str, dict[str, dict]] = defaultdict(dict)

    def upsert(self, vectors, namespace):
        for v in vectors:
            self.vectors[namespace][v["id"]] = v

    def query(self, *, vector, top_k, namespace, include_metadata, filter):
        def matches(meta):  # supports Pinecone's $eq and $in
            return all(meta.get(k) == c["$eq"] if "$eq" in c else meta.get(k) in c["$in"] for k, c in filter.items())

        scored = [
            {"id": vid, "score": sum(a * b for a, b in zip(vector, v["values"], strict=True)),
             "metadata": v["metadata"]}
            for vid, v in self.vectors[namespace].items()
            if matches(v["metadata"])
        ]
        scored.sort(key=lambda m: m["score"], reverse=True)
        return {"matches": scored[:top_k]}

    def list(self, *, prefix, namespace):
        ids = [i for i in self.vectors[namespace] if i.startswith(prefix)]
        for start in range(0, len(ids), 2):  # small pages, like Pinecone's paging
            yield ids[start : start + 2]

    def delete(self, *, ids, namespace):
        for i in ids:
            self.vectors[namespace].pop(i, None)

    def ids(self, namespace=None):
        """Vector ids in one namespace, or in all of them."""
        if namespace is None:
            return sorted(i for vectors in self.vectors.values() for i in vectors)
        return sorted(self.vectors[namespace])


class FakeMailer:
    """Keeps emails in a list instead of sending them."""

    def __init__(self):
        self.sent: list[dict] = []

    def send(self, *, to: str, subject: str, text: str, html: str | None = None) -> None:
        self.sent.append({"to": to, "subject": subject, "text": text, "html": html})
