"""Platform owner only: create, rename and suspend customer workspaces."""

from fastapi import APIRouter, HTTPException, status

from app.api.dependencies import DB, PlatformOwner
from app.schemas.workspaces import CreateWorkspaceRequest, UpdateWorkspaceRequest, WorkspaceOut
from app.services import audit_service, user_service, workspace_service

router = APIRouter(prefix="/api/platform", tags=["platform"])


def _error(exc: workspace_service.WorkspaceError | user_service.UserError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.message)


@router.get("/workspaces", response_model=list[WorkspaceOut])
def list_workspaces(db: DB, _owner: PlatformOwner) -> list[WorkspaceOut]:
    return workspace_service.list_all(db)


@router.post("/workspaces", response_model=WorkspaceOut, status_code=status.HTTP_201_CREATED)
def create_workspace(body: CreateWorkspaceRequest, db: DB, owner: PlatformOwner) -> WorkspaceOut:
    """Creates a customer workspace together with its first admin."""
    if user_service.get_by_email(db, body.admin_email) is not None:
        raise HTTPException(status_code=409, detail="A user with this email already exists.")
    try:
        ws = workspace_service.create(db, body.name)
    except workspace_service.WorkspaceError as exc:
        raise _error(exc) from None
    wid = str(ws["_id"])
    try:
        admin = user_service.create_user(db, name=body.admin_name, email=body.admin_email,
                                         password=body.admin_password, role="ADMIN", workspace_id=wid)
    except user_service.UserError as exc:
        db.workspaces.delete_one({"_id": ws["_id"]})  # don't leave a workspace nobody can enter
        raise _error(exc) from None

    actor = {"actor_id": str(owner["_id"]), "actor_email": owner["email"]}
    for workspace_id in {wid, owner["workspace_id"]}:  # visible to the new company and to the owner
        audit_service.record(db, action="workspace.created", resource_type="workspace", resource_id=wid, **actor,
                             workspace_id=workspace_id, metadata={"name": ws["name"], "admin_email": admin["email"]})
    audit_service.record(db, action="user.created", resource_type="user", resource_id=str(admin["_id"]), **actor,
                         workspace_id=wid, metadata={"email": admin["email"], "role": "ADMIN"})
    return workspace_service.to_out(db, ws)


@router.patch("/workspaces/{workspace_id}", response_model=WorkspaceOut)
def update_workspace(workspace_id: str, body: UpdateWorkspaceRequest, db: DB, owner: PlatformOwner) -> WorkspaceOut:
    try:
        ws, changes = workspace_service.update(db, workspace_id, actor=owner, name=body.name, is_active=body.is_active)
    except workspace_service.WorkspaceError as exc:
        raise _error(exc) from None
    if changes:
        action = ("workspace.suspended" if changes.get("is_active") is False
                  else "workspace.reactivated" if changes.get("is_active") else "workspace.renamed")
        for wid in {workspace_id, owner["workspace_id"]}:
            audit_service.record(db, action=action, resource_type="workspace", resource_id=workspace_id,
                                 actor_id=str(owner["_id"]), actor_email=owner["email"], workspace_id=wid,
                                 metadata={k: v for k, v in changes.items()} | {"name": ws["name"]})
    return workspace_service.to_out(db, ws)
