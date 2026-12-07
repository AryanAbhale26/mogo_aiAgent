"""Search the existing Pinecone index built by the notebook."""

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_pinecone import PineconeVectorStore
from pinecone import Pinecone

from app.agents.models import KBChunk
from app.core.config import Settings


class PineconeRetriever:
    def __init__(self, settings: Settings):
        if settings.pinecone_api_key is None:
            raise RuntimeError("PINECONE_API_KEY is not set.")
        embeddings = HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
            encode_kwargs={"normalize_embeddings": True},
        )
        client = Pinecone(api_key=settings.pinecone_api_key.get_secret_value())
        existing = {info["name"] for info in client.list_indexes()}
        if settings.pinecone_index_name not in existing:
            raise RuntimeError(
                f"Pinecone index '{settings.pinecone_index_name}' does not exist. "
                "Create it (or ingest documents) first, or set PINECONE_INDEX_NAME to an existing index."
            )
        self._store = PineconeVectorStore(
            index=client.Index(settings.pinecone_index_name),
            embedding=embeddings,
            namespace=settings.pinecone_namespace,
        )
        self._k = settings.retrieval_top_k
        self._namespace = settings.pinecone_namespace

    def search(self, query: str) -> list[KBChunk]:
        docs = self._store.similarity_search(query, k=self._k, namespace=self._namespace)
        chunks = []
        for doc in docs:
            page = doc.metadata.get("page_number", doc.metadata.get("page"))
            chunks.append(
                KBChunk(
                    content=doc.page_content,
                    source=str(doc.metadata.get("source", "unknown")),
                    page=int(page) if isinstance(page, (int, float)) else None,
                    metadata=dict(doc.metadata),
                )
            )
        return chunks
