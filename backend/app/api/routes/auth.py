"""Authentication routes: register, login, refresh, logout, and current session."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user, rate_limit_guard
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    TokenPairResponse,
    UserRead,
)
from app.schemas.common import ApiResponse
from app.services.auth_service import (
    authenticate_user,
    refresh_session,
    register_user,
    revoke_refresh_token,
)

router = APIRouter(
    prefix="/auth", tags=["Authentication"], dependencies=[Depends(rate_limit_guard)]
)


@router.post(
    "/register", response_model=ApiResponse[AuthResponse], status_code=status.HTTP_201_CREATED
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> ApiResponse[AuthResponse]:
    auth_result = register_user(db, payload)
    return ApiResponse(data=auth_result, message="Account created successfully.")


@router.post("/login", response_model=ApiResponse[AuthResponse])
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> ApiResponse[AuthResponse]:
    auth_result = authenticate_user(db, payload)
    return ApiResponse(data=auth_result, message="Signed in successfully.")


@router.post("/refresh", response_model=ApiResponse[TokenPairResponse])
def refresh(
    payload: RefreshTokenRequest, db: Session = Depends(get_db)
) -> ApiResponse[TokenPairResponse]:
    tokens = refresh_session(db, payload.refresh_token)
    return ApiResponse(data=tokens, message="Session refreshed.")


@router.post("/logout", response_model=ApiResponse[dict[str, bool]])
def logout(
    payload: RefreshTokenRequest, db: Session = Depends(get_db)
) -> ApiResponse[dict[str, bool]]:
    revoke_refresh_token(db, payload.refresh_token)
    return ApiResponse(data={"logged_out": True}, message="Signed out successfully.")


@router.get("/me", response_model=ApiResponse[UserRead])
def me(current_user: User = Depends(get_current_user)) -> ApiResponse[UserRead]:
    return ApiResponse(data=UserRead.model_validate(current_user))
