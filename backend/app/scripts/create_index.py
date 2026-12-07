"""Create the Pinecone index for uploaded documents. Run from backend/: python -m app.scripts.create_index"""

from app.core.config import get_settings
from app.vectorstore.pinecone_index import create_index


def main() -> None:
    settings = get_settings()
    created = create_index(settings)
    state = "Created" if created else "Already exists:"
    print(
        f"{state} index '{settings.pinecone_index_name}' "
        f"({settings.embedding_dimensions} dimensions, cosine, {settings.pinecone_cloud}/{settings.pinecone_region})"
    )


if __name__ == "__main__":
    main()
