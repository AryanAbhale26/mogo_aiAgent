"""Admin: the workspace's eval questions and eval runs."""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status

from app.api.dependencies import DB, FullAdminUser, get_chat_service
from app.evals import service as evals
from app.schemas.evals import EvalCaseIn, EvalCaseOut, EvalRunDetail, EvalRunOut
from app.services import audit_service
from app.services.chat_service import ChatService

router = APIRouter(prefix="/api/admin/evals", tags=["evals"])


def _error(exc: evals.EvalError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.message)


def _audit(db, admin: dict, action: str, resource_id: str, **metadata) -> None:
    audit_service.record(db, action=action, resource_type="eval", resource_id=resource_id,
                         actor_id=str(admin["_id"]), actor_email=admin["email"],
                         workspace_id=admin["workspace_id"], metadata=metadata)


@router.get("/cases", response_model=list[EvalCaseOut])
def list_cases(db: DB, admin: FullAdminUser) -> list[EvalCaseOut]:
    return evals.list_cases(db, admin["workspace_id"])


@router.post("/cases", response_model=EvalCaseOut, status_code=status.HTTP_201_CREATED)
def add_case(body: EvalCaseIn, db: DB, admin: FullAdminUser) -> EvalCaseOut:
    try:
        case = evals.add_case(db, admin["workspace_id"], body)
    except evals.EvalError as exc:
        raise _error(exc) from None
    _audit(db, admin, "eval.case_added", case.id, question=case.question[:120], expect=case.expect)
    return case


@router.post("/cases/sample", response_model=list[EvalCaseOut])
def add_sample_cases(db: DB, admin: FullAdminUser) -> list[EvalCaseOut]:
    """Adds questions that match the sample IT knowledge base PDF (for the demo)."""
    try:
        added = evals.add_sample_cases(db, admin["workspace_id"])
    except evals.EvalError as exc:
        raise _error(exc) from None
    _audit(db, admin, "eval.sample_cases_added", admin["workspace_id"], added=added)
    return evals.list_cases(db, admin["workspace_id"])


@router.delete("/cases/{case_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_case(case_id: str, db: DB, admin: FullAdminUser) -> None:
    try:
        evals.delete_case(db, admin["workspace_id"], case_id)
    except evals.EvalError as exc:
        raise _error(exc) from None
    _audit(db, admin, "eval.case_deleted", case_id)


@router.post("/runs", response_model=EvalRunOut, status_code=status.HTTP_202_ACCEPTED)
def start_run(db: DB, admin: FullAdminUser, background: BackgroundTasks,
              service: Annotated[ChatService, Depends(get_chat_service)]) -> EvalRunOut:
    """Starts a run in the background; poll GET /runs/{id} for progress."""
    try:
        run_id = evals.start_run(db, admin["workspace_id"], admin["email"])
    except evals.EvalError as exc:
        raise _error(exc) from None
    background.add_task(evals.run_eval, db, service, run_id)
    _audit(db, admin, "eval.run_started", run_id)
    return evals.get_run(db, admin["workspace_id"], run_id)


@router.get("/runs", response_model=list[EvalRunOut])
def list_runs(db: DB, admin: FullAdminUser) -> list[EvalRunOut]:
    return evals.list_runs(db, admin["workspace_id"])


@router.get("/runs/{run_id}", response_model=EvalRunDetail)
def get_run(run_id: str, db: DB, admin: FullAdminUser) -> EvalRunDetail:
    try:
        return evals.get_run(db, admin["workspace_id"], run_id)
    except evals.EvalError as exc:
        raise _error(exc) from None
