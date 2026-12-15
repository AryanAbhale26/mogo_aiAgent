"""All settings in one place, read from environment variables or the repo-root .env file."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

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

    app_name: str = "Mogo"
    # Where data created before workspaces existed is moved on first start.
    default_workspace_name: str = "Mogo"
    app_env: str = "development"
    # Where people open the website (links in emails point here; it may also call the API).
    frontend_url: str = "http://localhost:5173"
    # Other websites allowed to call this API from the browser, comma-separated
    # (for example Vercel preview URLs). FRONTEND_URL is always allowed.
    cors_origins: str = ""
    # When the website and the API are on DIFFERENT domains (e.g. a Vercel site calling a Render API),
    # the sign-in cookie must be "none" (sent across sites; this also forces Secure/HTTPS).
    # Keep "lax" when both are on one domain (local dev, docker compose, Kubernetes ingress).
    refresh_cookie_samesite: Literal["lax", "strict", "none"] = "lax"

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
    # One serverless index holds every uploaded document. Create it once with
    # `python -m app.scripts.create_index`; its dimension must match EMBEDDING_DIMENSIONS.
    pinecone_index_name: str = "mogo-knowledge"
    pinecone_namespace: str = "documents"
    pinecone_cloud: str = "aws"
    pinecone_region: str = "us-east-1"
    retrieval_top_k: int = 4

    # Gemini embeddings (verified: gemini-embedding-001 supports 768 output dimensions).
    gemini_embedding_model: str = "gemini-embedding-001"
    embedding_dimensions: int = 768
    # Free tier allows 100 embedded texts per minute; stay a little under. Raise on a paid plan.
    embedding_requests_per_minute: int = 90

    # Document uploads. Original files are kept on local disk (storage/ is git-ignored).
    storage_dir: Path = BACKEND_DIR / "storage" / "documents"
    max_upload_mb: int = 20
    max_files_per_upload: int = 10
    chunk_size: int = 1000
    chunk_overlap: int = 150
    max_chunks_per_document: int = 3000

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

    # Outgoing email, used for "forgot password" links. With Gmail: smtp.gmail.com:587,
    # SMTP_USERNAME = the Gmail address, SMTP_PASSWORD = a 16-character app password.
    # Without SMTP_USERNAME/SMTP_PASSWORD no email is sent (the backend log says so).
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_from: str | None = None  # defaults to SMTP_USERNAME
    smtp_timeout_seconds: float = 15
    password_reset_expire_minutes: int = 30
    password_reset_rate_limit_per_minute: int = 5

    # Public demo account (made with `python -m app.scripts.demo_user`). When it has used all its
    # questions, DEMO_NOTIFY_EMAIL gets an email with a one-click "Reset demo" link.
    demo_notify_email: str | None = None
    demo_max_uploads: int = 2
    demo_max_upload_mb: int = 5
    demo_reset_expire_days: int = 7

    @property
    def email_configured(self) -> bool:
        return bool(self.smtp_username and self.smtp_password and self.smtp_password.get_secret_value())

    @property
    def allowed_origins(self) -> list[str]:
        extra = [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]
        return list(dict.fromkeys([self.frontend_url.rstrip("/"), *extra]))

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
