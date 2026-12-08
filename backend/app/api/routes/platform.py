"""SUPERADMIN only: create companies and their admins, rename, suspend and reactivate them.

The super admin never sees a company's documents, chats or employees; only its admins and counts.
"""

from fastapi import APIRouter, HTTPException, status

from app.api.dependencies import DB, SuperAdmin
from app.schemas.users import UserOut
from app.schemas.workspaces import AddAdminRequest, CreateWorkspaceRequest, UpdateWorkspaceRequest, WorkspaceOut
from app.services import audit_service, user_service, workspace_service

router = APIRouter(prefix="/api/platform", tags=["platform"])


def _error(exc: workspace_service.WorkspaceError | user_service.UserError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.message)


def _audit(db, actor: dict, action: str, resource_type: str, resource_id: str, workspace_id: str, **metadata):
    """Recorded twice: in the platform log (no workspace) and in the company's own log."""
    for wid in (None, workspace_id):
        audit_service.record(db, action=action, resource_type=resource_type, resource_id=resource_id,
                             actor_id=str(actor["_id"]), actor_email=actor["email"], workspace_id=wid,
                             metadata=metadata)


def _workspace(db, workspace_id: str) -> dict:
    ws = workspace_service.get(db, workspace_id)
    if ws is None:
        raise HTTPException(status_code=404, detail="Company not found.")
    return ws


def _new_admin(db, actor: dict, wid: str, name: str, email: str, password: str) -> dict:
    if user_service.get_by_email(db, email) is not None:
        raise HTTPException(status_code=409, detail="A user with this email already exists.")
    try:
        admin = user_service.create_user(db, name=name, email=email, password=password, role="ADMIN",
                                         workspace_id=wid)
    except user_service.UserError as exc:
        raise _error(exc) from None
    _audit(db, actor, "user.created", "user", str(admin["_id"]), wid, email=admin["email"], role="ADMIN")
    return admin


@router.get("/workspaces", response_model=list[WorkspaceOut])
def list_workspaces(db: DB, _root: SuperAdmin) -> list[WorkspaceOut]:
    return workspace_service.list_all(db)


@router.post("/workspaces", response_model=WorkspaceOut, status_code=status.HTTP_201_CREATED)
def create_workspace(body: CreateWorkspaceRequest, db: DB, root: SuperAdmin) -> WorkspaceOut:
    """Creates a company together with its first admin."""
    if user_service.get_by_email(db, body.admin_email) is not None:
        raise HTTPException(status_code=409, detail="A user with this email already exists.")
    try:
        ws = workspace_service.create(db, body.name)
    except workspace_service.WorkspaceError as exc:
        raise _error(exc) from None
    wid = str(ws["_id"])
    try:
        _new_admin(db, root, wid, body.admin_name, body.admin_email, body.admin_password)
    except HTTPException:
        db.workspaces.delete_one({"_id": ws["_id"]})  # don't leave a company nobody can enter
        raise
    _audit(db, root, "workspace.created", "workspace", wid, wid, name=ws["name"], admin_email=body.admin_email)
    return workspace_service.to_out(db, ws)


@router.patch("/workspaces/{workspace_id}", response_model=WorkspaceOut)
def update_workspace(workspace_id: str, body: UpdateWorkspaceRequest, db: DB, root: SuperAdmin) -> WorkspaceOut:
    try:
        ws, changes = workspace_service.update(db, workspace_id, actor=root, name=body.name, is_active=body.is_active)
    except workspace_service.WorkspaceError as exc:
        raise _error(exc) from None
    if changes:
        action = ("workspace.suspended" if changes.get("is_active") is False
                  else "workspace.reactivated" if changes.get("is_active") else "workspace.renamed")
        _audit(db, root, action, "workspace", workspace_id, workspace_id, **changes, name=ws["name"])
    return workspace_service.to_out(db, ws)


@router.get("/workspaces/{workspace_id}/admins", response_model=list[UserOut])
def list_admins(workspace_id: str, db: DB, _root: SuperAdmin) -> list[UserOut]:
    ws = _workspace(db, workspace_id)
    admins = db.users.find({"workspace_id": workspace_id, "role": "ADMIN"}).sort("created_at", 1)
    return [user_service.to_out(a, ws["name"]) for a in admins]


@router.post("/workspaces/{workspace_id}/admins", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def add_admin(workspace_id: str, body: AddAdminRequest, db: DB, root: SuperAdmin) -> UserOut:
    ws = _workspace(db, workspace_id)
    return user_service.to_out(_new_admin(db, root, workspace_id, body.name, body.email, body.password), ws["name"])
