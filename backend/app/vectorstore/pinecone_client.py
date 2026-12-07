"""The document knowledge base: vectors in Pinecone, permissions and status in MongoDB.

Pinecone is only a search index. Before any search result reaches the agent, MongoDB
confirms the document still exists and that the result belongs to its live version.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any, Protocol

from bson import ObjectId
from pymongo.database import Database

from app.agents.models import KBChunk

UPSERT_BATCH = 100
ACCESS_SCOPE = "company"


class Embedder(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...
    def embed_query(self, text: str) -> list[float]: ...


class VectorIndex(Protocol):
    """The parts of the Pinecone Index object we use."""

    def upsert(self, vectors: list[dict], namespace: str) -> Any: ...
    def query(self, *, vector: list[float], top_k: int, namespace: str, include_metadata: bool,
              filter: dict) -> Any: ...
    def delete(self, *, ids: list[str], namespace: str) -> Any: ...
    def list(self, *, prefix: str, namespace: str) -> Iterable[list[str]]: ...


def vector_id(document_id: str, version: int, chunk_index: int) -> str:
    """Stable ids: re-running the same version overwrites instead of duplicating."""
    return f"{document_id}-v{version}-c{chunk_index:05d}"


def version_prefix(document_id: str, version: int) -> str:
    return f"{document_id}-v{version}-"


def _field(obj: Any, name: str) -> Any:
    return obj.get(name) if isinstance(obj, dict) else getattr(obj, name, None)


@dataclass
class KnowledgeBase:
    embedder: Embedder
    index: VectorIndex
    namespace: str

    def upsert(self, vectors: list[dict]) -> None:
        for start in range(0, len(vectors), UPSERT_BATCH):
            self.index.upsert(vectors=vectors[start : start + UPSERT_BATCH], namespace=self.namespace)

    def delete_prefix(self, prefix: str) -> None:
        """Delete every vector whose id starts with prefix (a whole document or one version)."""
        for ids in self.index.list(prefix=prefix, namespace=self.namespace):
            if ids:
                self.index.delete(ids=list(ids), namespace=self.namespace)

    def query(self, text: str, top_k: int) -> list[tuple[str, float, dict]]:
        result = self.index.query(
            vector=self.embedder.embed_query(text), top_k=top_k, namespace=self.namespace,
            include_metadata=True, filter={"access_scope": {"$eq": ACCESS_SCOPE}},
        )
        return [(_field(m, "id"), float(_field(m, "score") or 0), dict(_field(m, "metadata") or {}))
                for m in (_field(result, "matches") or [])]


class PineconeRetriever:
    """What the agent calls to search company documents."""

    def __init__(self, kb: KnowledgeBase, db: Database, top_k: int):
        self._kb = kb
        self._db = db
        self._k = top_k

    def search(self, query: str) -> list[KBChunk]:
        matches = self._kb.query(query, top_k=self._k * 3)  # extra, in case some are filtered out
        doc_ids = {m["document_id"] for _, _, m in matches if ObjectId.is_valid(str(m.get("document_id", "")))}
        live = {
            str(d["_id"]): d
            for d in self._db.documents.find(
                {"_id": {"$in": [ObjectId(i) for i in doc_ids]}, "status": {"$ne": "DELETING"},
                 "indexed_version": {"$ne": None}},
                {"indexed_version": 1, "original_filename": 1},
            )
        }
        chunks: list[KBChunk] = []
        for _, score, meta in matches:
            doc = live.get(str(meta.get("document_id")))
            if doc is None or meta.get("document_version") != doc["indexed_version"]:
                continue  # deleted, replaced, or not finished indexing
            page = meta.get("page_number")
            chunks.append(
                KBChunk(
                    content=str(meta.get("text", "")),
                    source=doc.get("original_filename") or str(meta.get("filename", "unknown")),
                    page=int(page) if isinstance(page, (int, float)) else None,
                    metadata={k: v for k, v in meta.items() if k != "text"} | {"score": score},
                )
            )
            if len(chunks) == self._k:
                break
        return chunks
