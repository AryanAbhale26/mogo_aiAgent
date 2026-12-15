from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import CompanyRole, Role


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    role: Role
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_login_at: datetime | None = None
    workspace_id: str | None = None  # None only for the SUPERADMIN
    workspace_name: str | None = None
    # Demo accounts only: how many questions they may ask in total, and how many are left.
    # None means unlimited (every normal account).
    question_limit: int | None = None
    questions_left: int | None = None
    is_demo: bool = False  # the public demo account: no Users, Audit, Settings or Evals


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=10, max_length=200)
    new_password: str = Field(min_length=1, max_length=200)  # real rules: user_service.check_new_password


class MessageResponse(BaseModel):
    detail: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class CreateUserRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=10, max_length=200)
    role: CompanyRole = "EMPLOYEE"


class UpdateUserRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    role: CompanyRole | None = None
    is_active: bool | None = None
