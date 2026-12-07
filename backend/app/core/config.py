"""All settings in one place, read from environment variables or the repo-root .env file."""

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # atlas-credentials.env is the file MongoDB Atlas generated (holds MONGODB_URI).
        env_file=(REPO_ROOT / ".env", REPO_ROOT / "atlas-credentials.env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Mogo IT Support Copilot"
    app_env: str = "development"
    frontend_url: str = "http://localhost:5173"

    # Google Gemini is the only LLM provider. Older .env key names are still accepted.
    gemini_api_key: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("GEMINI_API_KEY", "Gemini_api")
    )
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_timeout_seconds: float = 60
    gemini_max_retries: int = 2

    pinecone_api_key: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("PINECONE_API_KEY", "picone_api")
    )
    pinecone_index_name: str = "industry-agentic-rag-kb"
    pinecone_namespace: str = "langgraph-agentic-rag"
    retrieval_top_k: int = 4

    # Same local embedding model the notebook used to build the existing 384-dimension index.
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    tavily_api_key: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("TAVILY_API_KEY", "Tavily_api")
    )
    tavily_max_results: int = 5

    max_question_chars: int = 2000
    max_rewrites: int = 1
    chat_rate_limit_per_minute: int = 10

    # MongoDB: primary application database (users, chats, audit logs, documents).
    mongodb_uri: SecretStr | None = None
    mongodb_database: str = "mogo"
    mongodb_timeout_ms: int = 8000

    # Login tokens. Set JWT_SECRET_KEY in .env; without it a random key is made at startup
    # (development only), which signs everyone out whenever the server restarts.
    jwt_secret_key: SecretStr | None = None
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_minutes: int = 60 * 24 * 7
    login_rate_limit_per_minute: int = 10

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
