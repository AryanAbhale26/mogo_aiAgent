from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class WorkspaceOut(BaseModel):
    id: str
    name: str
    slug: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    user_count: int = 0
    admin_count: int = 0
    document_count: int = 0


class CreateWorkspaceRequest(BaseModel):
    """A new customer company and its first admin, created together."""

    name: str = Field(min_length=1, max_length=100)
    admin_name: str = Field(min_length=1, max_length=120)
    admin_email: EmailStr
    admin_password: str = Field(min_length=10, max_length=200)


class UpdateWorkspaceRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    is_active: bool | None = None


class AddAdminRequest(BaseModel):
    """Another admin for an existing company (e.g. when its first admin leaves)."""

    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=10, max_length=200)
