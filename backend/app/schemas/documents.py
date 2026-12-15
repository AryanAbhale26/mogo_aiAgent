from datetime import datetime

from pydantic import BaseModel, Field


class UserRef(BaseModel):
    id: str
    name: str | None = None
    email: str | None = None


class DocumentOut(BaseModel):
    id: str
    # The name people see (in the documents list, the chat's document picker and answer sources).
    # The admin gives it at upload; older documents fall back to the file name.
    title: str
    original_filename: str
    mime_type: str
    file_size: int
    checksum: str
    status: str
    current_version: int
    indexed_version: int | None = None
    chunk_count: int | None = None
    page_count: int | None = None
    last_error: str | None = None
    uploaded_by: UserRef
    created_at: datetime
    updated_at: datetime


class VersionOut(BaseModel):
    version_number: int
    original_filename: str
    file_size: int
    checksum: str
    created_at: datetime
    created_by: UserRef


class JobOut(BaseModel):
    id: str
    document_id: str
    original_filename: str
    version_number: int
    status: str
    retry_count: int
    error_message: str | None = None
    chunk_count: int | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None


class DocumentDetail(DocumentOut):
    versions: list[VersionOut]
    jobs: list[JobOut]


class UploadResult(BaseModel):
    filename: str
    document: DocumentOut | None = None
    error: str | None = None


class SettingsOut(BaseModel):
    """Non-secret configuration shown on the admin Settings page."""

    app_env: str
    gemini_model: str
    gemini_embedding_model: str
    embedding_dimensions: int
    pinecone_index_name: str
    pinecone_namespace: str
    retrieval_top_k: int
    chunk_size: int
    chunk_overlap: int
    max_upload_mb: int
    max_files_per_upload: int
    max_rewrites: int
    web_search_enabled: bool
    knowledge_base_ready: bool
    knowledge_base_error: str | None = None


class RenameDocumentRequest(BaseModel):
    title: str = Field(min_length=1, max_length=120)


class ChatDocument(BaseModel):
    """A document someone can pick in the chat, to search only that document."""
    id: str
    title: str
