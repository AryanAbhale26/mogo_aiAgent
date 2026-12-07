from typing import Annotated

import jwt
from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials

from app.api.dependencies import (
    DB,
    AppSettings,
    CurrentUser,
    bearer,
    client_ip,
    login_rate_limit,
)
from app.core.config import Settings
from app.core.security import decode_access_token
from app.schemas.users import LoginRequest, TokenResponse, UserOut
from app.services import auth_service, user_service

router = APIRouter(prefix="/api/auth", tags=["auth"])

REFRESH_COOKIE = "mogo_refresh"

# There is no public sign-up: admins create accounts (POST /api/admin/users),
# and the first admin is created with `python -m app.scripts.create_admin`.


def _set_refresh_cookie(response: Response, settings: Settings, token: str) -> None:
    response.set_cookie(
        REFRESH_COOKIE,
        token,
        max_age=settings.jwt_refresh_token_expire_minutes * 60,
        httponly=True,  # JavaScript can't read it
        secure=settings.is_production,
        samesite="lax",
        path="/api/auth",
    )


def _token_response(db, settings: Settings, user: dict, access: str) -> TokenResponse:
    return TokenResponse(access_token=access, expires_in=settings.jwt_access_token_expire_minutes * 60,
                         user=user_service.to_out_with_workspace(db, user))


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(login_rate_limit)])
def login(body: LoginRequest, request: Request, response: Response, db: DB, settings: AppSettings) -> TokenResponse:
    try:
        user, access, refresh = auth_service.login(db, settings, email=body.email, password=body.password,
                                                   ip=client_ip(request))
    except auth_service.AuthError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=exc.message) from None
    _set_refresh_cookie(response, settings, refresh)
    return _token_response(db, settings, user, access)


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    response: Response,
    db: DB,
    settings: AppSettings,
    mogo_refresh: Annotated[str | None, Cookie()] = None,
) -> TokenResponse:
    if not mogo_refresh:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in to continue.")
    try:
        user, access, new_refresh = auth_service.refresh(db, settings, mogo_refresh)
    except auth_service.AuthError as exc:
        response.delete_cookie(REFRESH_COOKIE, path="/api/auth")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=exc.message) from None
    _set_refresh_cookie(response, settings, new_refresh)
    return _token_response(db, settings, user, access)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    db: DB,
    settings: AppSettings,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    mogo_refresh: Annotated[str | None, Cookie()] = None,
) -> None:
    """Works even with an expired access token, so signing out always succeeds."""
    user = None
    if credentials is not None:
        try:
            payload = decode_access_token(settings, credentials.credentials)
            user = user_service.get_by_id(db, str(payload.get("sub", "")))
        except jwt.PyJWTError:
            user = None
    auth_service.logout(db, mogo_refresh, user)
    response.delete_cookie(REFRESH_COOKIE, path="/api/auth")


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser, db: DB) -> UserOut:
    return user_service.to_out_with_workspace(db, user)
