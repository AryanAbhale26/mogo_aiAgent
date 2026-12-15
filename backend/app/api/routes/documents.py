"""Admin-only document management, ingestion monitor and settings."""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse

from app.api.dependencies import DB, KB, AdminUser, AppSettings, FullAdminUser
from app.core.config import Settings
from app.ingestion.files import FileRejected, check_file
from app.ingestion.pipeline import IngestionPipeline
from app.schemas.common import Page
from app.schemas.documents import (
    DocumentDetail,
    DocumentOut,
    JobOut,
    RenameDocumentRequest,
    SettingsOut,
    UploadResult,
)
from app.services import document_service

router = APIRouter(prefix="/api/admin", tags=["documents"])

PageNo = Annotated[int, Query(ge=1)]
PageSize = Annotated[int, Query(ge=1, le=100)]


def _error(exc: document_service.DocumentError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.message)


async def _read(upload: UploadFile, settings: Settings, admin: dict | None = None):
    limit_mb = settings.demo_max_upload_mb if admin and admin.get("is_demo") else settings.max_upload_mb
    max_bytes = limit_mb * 1024 * 1024
    data = await upload.read(max_bytes + 1)  # never read more than the limit allows
    return check_file(upload.filename, data, max_bytes)


DEMO_NOT_YOURS = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")


def _only_own(admin: dict) -> str | None:
    """The demo account only sees what it uploaded (the chat still answers from every document)."""
    return str(admin["_id"]) if admin.get("is_demo") else None


def _demo_must_own(db, admin: dict, document_id: str) -> None:
    """The public demo account may only see or touch its own uploads, never the sample documents:
    to the demo, other documents don't exist."""
    if not admin.get("is_demo"):
        return
    try:
        owner = document_service.uploader_of(db, admin["workspace_id"], document_id)
    except document_service.DocumentError as exc:
        raise _error(exc) from None
    if owner != str(admin["_id"]):
        raise DEMO_NOT_YOURS


def _schedule(tasks: BackgroundTasks, db, settings: Settings, kb, job_id: str) -> None:
    # Runs after the response is sent, so the admin doesn't wait for embeddings.
    tasks.add_task(IngestionPipeline(db, settings, kb).run, job_id)


@router.post("/documents", response_model=list[UploadResult])
async def upload_documents(
    tasks: BackgroundTasks, db: DB, settings: AppSettings, kb: KB, admin: AdminUser,
    files: Annotated[list[UploadFile], File(description="PDF, DOCX or TXT files")],
    titles: Annotated[list[str] | None, Form(description="A name for each file, in the same order")] = None,
) -> list[UploadResult]:
    if not files:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Choose at least one file.")
    if len(files) > settings.max_files_per_upload:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"Upload at most {settings.max_files_per_upload} files at a time.")
    results: list[UploadResult] = []
    demo_uploads = (db.documents.count_documents({"workspace_id": admin["workspace_id"],
                                                  "uploaded_by": str(admin["_id"])})
                    if admin.get("is_demo") else 0)
    titles = titles or []
    for position, upload in enumerate(files):
        name = upload.filename or "document"
        title = titles[position] if position < len(titles) else None
        if admin.get("is_demo") and demo_uploads >= settings.demo_max_uploads:
            results.append(UploadResult(filename=name, error=f"The demo allows {settings.demo_max_uploads} "
                                                             "uploaded documents. Delete one to add another."))
            continue
        try:
            checked = await _read(upload, settings, admin)
            document, job_id = document_service.upload(db, settings, checked, admin, title=title)
        except FileRejected as exc:
            results.append(UploadResult(filename=name, error=str(exc)))
            continue
        except document_service.DocumentError as exc:
            results.append(UploadResult(filename=name, error=exc.message))
            continue
        _schedule(tasks, db, settings, kb, job_id)
        demo_uploads += 1
        results.append(UploadResult(filename=name, document=document))
    return results


@router.get("/documents", response_model=Page[DocumentOut])
def list_documents(db: DB, admin: AdminUser, page: PageNo = 1, page_size: PageSize = 20,
                   search: str | None = None, status_filter: Annotated[str | None, Query(alias="status")] = None):
    items, total = document_service.list_documents(db, workspace_id=admin["workspace_id"], page=page,
                                                   page_size=page_size, search=search, status=status_filter,
                                                   uploaded_by=_only_own(admin))
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.get("/documents/{document_id}", response_model=DocumentDetail)
def get_document(document_id: str, db: DB, admin: AdminUser) -> DocumentDetail:
    _demo_must_own(db, admin, document_id)
    try:
        return document_service.get_detail(db, admin["workspace_id"], document_id)
    except document_service.DocumentError as exc:
        raise _error(exc) from None


@router.get("/documents/{document_id}/file")
def download_document(document_id: str, db: DB, admin: AdminUser) -> FileResponse:
    _demo_must_own(db, admin, document_id)
    try:
        path, filename, mime = document_service.stored_file(db, admin["workspace_id"], document_id)
    except document_service.DocumentError as exc:
        raise _error(exc) from None
    return FileResponse(path, media_type=mime, filename=filename)


@router.patch("/documents/{document_id}", response_model=DocumentOut)
def rename_document(document_id: str, body: RenameDocumentRequest, db: DB, admin: AdminUser) -> DocumentOut:
    _demo_must_own(db, admin, document_id)
    try:
        return document_service.rename(db, document_id, body.title, admin)
    except document_service.DocumentError as exc:
        raise _error(exc) from None


@router.post("/documents/{document_id}/replace", response_model=DocumentOut)
async def replace_document(document_id: str, tasks: BackgroundTasks, db: DB, settings: AppSettings, kb: KB,
                           admin: AdminUser, file: Annotated[UploadFile, File()]) -> DocumentOut:
    _demo_must_own(db, admin, document_id)
    try:
        checked = await _read(file, settings, admin)
        document, job_id = document_service.replace(db, settings, document_id, checked, admin)
    except FileRejected as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from None
    except document_service.DocumentError as exc:
        raise _error(exc) from None
    _schedule(tasks, db, settings, kb, job_id)
    return document


@router.post("/documents/{document_id}/retry", response_model=DocumentOut)
def retry_document(document_id: str, tasks: BackgroundTasks, db: DB, settings: AppSettings, kb: KB,
                   admin: AdminUser) -> DocumentOut:
    _demo_must_own(db, admin, document_id)
    try:
        document, job_id = document_service.retry(db, document_id, admin)
    except document_service.DocumentError as exc:
        raise _error(exc) from None
    _schedule(tasks, db, settings, kb, job_id)
    return document


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: str, db: DB, settings: AppSettings, kb: KB, admin: AdminUser) -> None:
    _demo_must_own(db, admin, document_id)
    try:
        document_service.delete(db, settings, kb, document_id, admin)
    except document_service.DocumentError as exc:
        raise _error(exc) from None


@router.get("/ingestion-jobs", response_model=Page[JobOut])
def list_jobs(db: DB, admin: AdminUser, page: PageNo = 1, page_size: PageSize = 30,
              status_filter: Annotated[str | None, Query(alias="status")] = None):
    items, total = document_service.list_jobs(db, workspace_id=admin["workspace_id"], page=page,
                                              page_size=page_size, status=status_filter,
                                              uploaded_by=_only_own(admin))
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.get("/settings", response_model=SettingsOut)
def get_settings_view(request: Request, settings: AppSettings, admin: FullAdminUser) -> SettingsOut:
    errors = getattr(request.app.state, "startup_errors", {})
    return SettingsOut(
        app_env=settings.app_env, gemini_model=settings.gemini_model,
        gemini_embedding_model=settings.gemini_embedding_model, embedding_dimensions=settings.embedding_dimensions,
        pinecone_index_name=settings.pinecone_index_name,
        pinecone_namespace=f"{settings.pinecone_namespace}-{admin['workspace_id']}",
        retrieval_top_k=settings.retrieval_top_k, chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap, max_upload_mb=settings.max_upload_mb,
        max_files_per_upload=settings.max_files_per_upload, max_rewrites=settings.max_rewrites,
        web_search_enabled=settings.tavily_api_key is not None,
        knowledge_base_ready=getattr(request.app.state, "knowledge_base", None) is not None,
        knowledge_base_error=errors.get("knowledge_base"),
    )
