from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.settings import get_settings
from app.db.database import get_db
from app.db.models import User
from app.schemas import (
    RefreshResponse,
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
)
from app.services.auth_service import (
    AuthService,
    create_access_token,
    create_refresh_token,
    refresh_access_token,
)

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)
_s = get_settings()
bearer = HTTPBearer(auto_error=True)


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
async def register(body: UserRegister, db: AsyncSession = Depends(get_db)):
    """Register a new user account."""
    user = await AuthService.register_user(db, body.email, body.password)
    logger.info("New user registered: %s", body.email)
    return user


@router.post("/login", response_model=TokenResponse)
async def login(body: UserLogin, db: AsyncSession = Depends(get_db)):
    """Authenticate and return access + refresh tokens."""
    user = await AuthService.authenticate(db, body.email, body.password)
    access = create_access_token(user.id)
    refresh = create_refresh_token(user.id)
    logger.info("User logged in: %s", body.email)
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=_s.access_token_expire_minutes * 60,
        user=UserResponse.model_validate(user),
    )


@router.post("/refresh", response_model=RefreshResponse)
async def refresh(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    """Exchange a refresh token for a new access token."""
    new_access = refresh_access_token(credentials.credentials)
    return RefreshResponse(
        access_token=new_access, expires_in=_s.access_token_expire_minutes * 60
    )


@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user)):
    """Logout endpoint (stateless — client must discard tokens)."""
    logger.info("User logged out: %s", current_user.email)
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse)
async def me(current_user: User = Depends(get_current_user)):
    """Return the currently authenticated user."""
    return current_user
