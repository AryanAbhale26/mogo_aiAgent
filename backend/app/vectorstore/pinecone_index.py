"""Open (or create) the Pinecone index that holds uploaded documents."""

from pinecone import Pinecone, ServerlessSpec

from app.core.config import Settings


def _client(settings: Settings) -> Pinecone:
    if settings.pinecone_api_key is None:
        raise RuntimeError("PINECONE_API_KEY is not set.")
    return Pinecone(api_key=settings.pinecone_api_key.get_secret_value())


def create_index(settings: Settings) -> bool:
    """Creates the serverless index if missing. Returns True if it was created now."""
    client = _client(settings)
    if settings.pinecone_index_name in {i["name"] for i in client.list_indexes()}:
        return False
    client.create_index(
        name=settings.pinecone_index_name,
        dimension=settings.embedding_dimensions,
        metric="cosine",
        spec=ServerlessSpec(cloud=settings.pinecone_cloud, region=settings.pinecone_region),
    )
    return True


def open_index(settings: Settings):
    """Returns the index after checking it exists and matches the embedding size."""
    client = _client(settings)
    name = settings.pinecone_index_name
    if name not in {i["name"] for i in client.list_indexes()}:
        raise RuntimeError(
            f"Pinecone index '{name}' does not exist. Create it with: python -m app.scripts.create_index"
        )
    description = client.describe_index(name)
    if description.dimension != settings.embedding_dimensions:
        raise RuntimeError(
            f"Pinecone index '{name}' has dimension {description.dimension}, but EMBEDDING_DIMENSIONS is "
            f"{settings.embedding_dimensions}. Use a new index name or change EMBEDDING_DIMENSIONS."
        )
    return client.Index(name)
