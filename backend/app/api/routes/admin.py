from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.dependencies import DB, FullAdminUser
from app.schemas.admin import AuditLogOut, DashboardOut
from app.schemas.common import CompanyRole, Page
from app.schemas.users import CreateUserRequest, UpdateUserRequest, UserOut
from app.services import audit_service, dashboard_service, user_service

router = APIRouter(prefix="/api/admin", tags=["admin"])

PageNo = Annotated[int, Query(ge=1)]
PageSize = Annotated[int, Query(ge=1, le=100)]


def _user_error(exc: user_service.UserError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.message)


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(db: DB, admin: FullAdminUser) -> DashboardOut:
    return dashboard_service.build_dashboard(db, admin["workspace_id"])


@router.get("/users", response_model=Page[UserOut])
def list_users(db: DB, admin: FullAdminUser, page: PageNo = 1, page_size: PageSize = 20,
               search: Annotated[str | None, Query(max_length=100)] = None,
               role: CompanyRole | None = None) -> Page[UserOut]:
    items, total = user_service.list_users(db, workspace_id=admin["workspace_id"], page=page, page_size=page_size,
                                           search=search, role=role)
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(body: CreateUserRequest, db: DB, admin: FullAdminUser) -> UserOut:
    try:
        user = user_service.create_user(db, name=body.name, email=body.email, password=body.password, role=body.role,
                                        workspace_id=admin["workspace_id"])
    except user_service.UserError as exc:
        raise _user_error(exc) from None
    audit_service.record(db, action="user.created", resource_type="user", resource_id=str(user["_id"]),
                         actor_id=str(admin["_id"]), actor_email=admin["email"], workspace_id=admin["workspace_id"],
                         metadata={"email": user["email"], "role": user["role"]})
    return user_service.to_out(user)


@router.get("/users/{user_id}", response_model=UserOut)
def get_user(user_id: str, db: DB, admin: FullAdminUser) -> UserOut:
    user = user_service.get_in_workspace(db, admin["workspace_id"], user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    return user_service.to_out(user)


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(user_id: str, body: UpdateUserRequest, db: DB, admin: FullAdminUser) -> UserOut:
    before = user_service.get_in_workspace(db, admin["workspace_id"], user_id)
    try:
        user, changes = user_service.update_user(db, actor=admin, user_id=user_id, name=body.name, role=body.role,
                                                 is_active=body.is_active)
    except user_service.UserError as exc:
        raise _user_error(exc) from None

    actor = {"actor_id": str(admin["_id"]), "actor_email": admin["email"], "workspace_id": admin["workspace_id"]}
    if "role" in changes:
        audit_service.record(db, action="user.role_changed", resource_type="user", resource_id=user_id, **actor,
                             metadata={"from": before["role"], "to": changes["role"], "email": user["email"]})
    if "is_active" in changes:
        audit_service.record(db, action="user.reactivated" if changes["is_active"] else "user.deactivated",
                             resource_type="user", resource_id=user_id, **actor, metadata={"email": user["email"]})
    if "name" in changes:
        audit_service.record(db, action="user.updated", resource_type="user", resource_id=user_id, **actor,
                             metadata={"fields": ["name"]})
    return user_service.to_out(user)


@router.delete("/users/{user_id}", response_model=UserOut)
def deactivate_user(user_id: str, db: DB, admin: FullAdminUser) -> UserOut:
    """Deactivates instead of deleting, so audit history keeps pointing at a real account."""
    return update_user(user_id, UpdateUserRequest(is_active=False), db, admin)


@router.get("/audit-logs", response_model=Page[AuditLogOut])
def audit_logs(db: DB, admin: FullAdminUser, page: PageNo = 1, page_size: PageSize = 50,
               action: Annotated[str | None, Query(max_length=60)] = None,
               actor_id: Annotated[str | None, Query(max_length=40)] = None) -> Page[AuditLogOut]:
    items, total = audit_service.list_logs(db, workspace_id=admin["workspace_id"], page=page, page_size=page_size,
                                           action=action, actor_id=actor_id)
    return Page(items=items, total=total, page=page, page_size=page_size)
