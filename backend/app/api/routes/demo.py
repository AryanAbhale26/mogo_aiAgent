"""The "Reset demo" link from the owner's email. No login: the one-time token is the permission."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.api.dependencies import DB, KB, AppSettings, password_reset_rate_limit
from app.services import demo_service

router = APIRouter(prefix="/api/demo", tags=["demo"], dependencies=[Depends(password_reset_rate_limit)])

Token = Annotated[str, Query(min_length=10, max_length=200)]


class DemoResetRequest(BaseModel):
    token: str = Field(min_length=10, max_length=200)


class DemoResetPreview(BaseModel):
    email: str
    question_limit: int
    questions_left: int
    documents: int
    conversations: int


class DemoResetResult(BaseModel):
    documents_deleted: int
    documents_kept: int
    conversations_deleted: int
    questions_left: int


def _error(exc: demo_service.DemoResetError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.message)


@router.get("/reset", response_model=DemoResetPreview)
def reset_preview(token: Token, db: DB) -> DemoResetPreview:
    """Only looks: opening the link (or an email scanner opening it) changes nothing."""
    try:
        return DemoResetPreview(**demo_service.preview(db, token))
    except demo_service.DemoResetError as exc:
        raise _error(exc) from None


@router.post("/reset", response_model=DemoResetResult)
def reset(body: DemoResetRequest, db: DB, settings: AppSettings, kb: KB) -> DemoResetResult:
    try:
        return DemoResetResult(**demo_service.reset(db, settings, kb, body.token))
    except demo_service.DemoResetError as exc:
        raise _error(exc) from None
