from __future__ import annotations

from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthenticationError
from app.db.database import get_db
from app.db.models import User
from app.services.auth_service import verify_token

bearer_scheme = HTTPBearer(auto_error=True)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """FastAPI dependency: resolve the authenticated user from a Bearer access token."""
    payload = verify_token(credentials.credentials)
    if payload.get("type") != "access":
        raise AuthenticationError("Token is not an access token")
    user_id = payload.get("sub")
    if not user_id:
        raise AuthenticationError("Invalid token payload")
    try:
        user_uuid = UUID(str(user_id))
    except ValueError as exc:
        raise AuthenticationError("Invalid token subject") from exc
    user = await db.scalar(
        select(User).where(
            User.id == user_uuid, User.deleted_at.is_(None), User.is_active.is_(True)
        )
    )
    if user is None:
        raise AuthenticationError("User not found or inactive")
    return user
