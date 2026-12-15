
"""The document knowledge base: vectors in Pinecone, permissions and status in MongoDB.

Pinecone is only a search index. Before any search result reaches the agent, MongoDB
confirms the document still exists, belongs to the asking user's workspace, and that the
result comes from its live version. Each workspace also has its own Pinecone namespace,
so one company's search never even looks at another company's vectors.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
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
    namespace: str  # prefix; each workspace gets "<prefix>-<workspace id>"

    def namespace_for(self, workspace_id: str) -> str:
        if not workspace_id:
            raise ValueError("A workspace is required for every knowledge-base operation.")
        return f"{self.namespace}-{workspace_id}"

    def upsert(self, vectors: list[dict], workspace_id: str) -> None:
        namespace = self.namespace_for(workspace_id)
        for start in range(0, len(vectors), UPSERT_BATCH):
            self.index.upsert(vectors=vectors[start : start + UPSERT_BATCH], namespace=namespace)

    def delete_prefix(self, prefix: str, workspace_id: str) -> None:
        """Delete every vector whose id starts with prefix (a whole document or one version)."""
        namespace = self.namespace_for(workspace_id)
        for ids in self.index.list(prefix=prefix, namespace=namespace):
            if ids:
                self.index.delete(ids=list(ids), namespace=namespace)

    def query(self, text: str, top_k: int, workspace_id: str,
              document_ids: list[str] | None = None) -> list[tuple[str, float, dict]]:
        conditions = {"access_scope": {"$eq": ACCESS_SCOPE}, "workspace_id": {"$eq": workspace_id}}
        if document_ids:
            conditions["document_id"] = {"$in": list(document_ids)}  # only the documents the user picked
        result = self.index.query(
            vector=self.embedder.embed_query(text), top_k=top_k, namespace=self.namespace_for(workspace_id),
            include_metadata=True,
            filter=conditions,
        )
        return [(_field(m, "id"), float(_field(m, "score") or 0), dict(_field(m, "metadata") or {}))
                for m in (_field(result, "matches") or [])]


class PineconeRetriever:
    """What the agent calls to search company documents."""

    def __init__(self, kb: KnowledgeBase, db: Database, top_k: int):
        self._kb = kb
        self._db = db
        self._k = top_k

    def search(self, query: str, workspace_id: str, document_ids: list[str] | None = None) -> list[KBChunk]:
        if not workspace_id:
            return []  # never search without knowing whose documents to use
        matches = self._kb.query(query, top_k=self._k * 3, workspace_id=workspace_id,  # extra, some get filtered
                                 document_ids=document_ids)
        doc_ids = {m["document_id"] for _, _, m in matches if ObjectId.is_valid(str(m.get("document_id", "")))}
        live = {
            str(d["_id"]): d
            for d in self._db.documents.find(
                {"_id": {"$in": [ObjectId(i) for i in doc_ids]}, "workspace_id": workspace_id,
                 "status": {"$ne": "DELETING"}, "indexed_version": {"$ne": None}},
                {"indexed_version": 1, "original_filename": 1, "title": 1},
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
                    # Same name as the chat's document picker: the title, else the file name without extension.
                    source=doc.get("title") or Path(doc.get("original_filename") or "").stem
                    or str(meta.get("filename", "unknown")),
                    page=int(page) if isinstance(page, (int, float)) else None,
                    metadata={k: v for k, v in meta.items() if k != "text"} | {"score": score},
                )
            )
            if len(chunks) == self._k:
                break
        return chunks
