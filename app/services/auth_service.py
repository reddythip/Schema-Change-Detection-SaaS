from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from jose import JWTError, jwt  # type: ignore[import-untyped]
from passlib.context import CryptContext  # type: ignore[import-untyped]
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    AuthenticationError,
    ResourceConflictError,
    ValidationError,
)
from app.core.settings import get_settings
from app.db.models import User

logger = logging.getLogger(__name__)
_s = get_settings()
_pwd = CryptContext(
    schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=_s.bcrypt_rounds
)


def hash_password(pwd: str) -> str:
    """Hash a plain-text password with bcrypt."""
    return _pwd.hash(pwd)


def verify_password(pwd: str, hsh: str) -> bool:
    """Return True if pwd matches the stored bcrypt hash."""
    return _pwd.verify(pwd, hsh)


def create_access_token(
    user_id: UUID, expires: int = _s.access_token_expire_minutes
) -> str:
    """Generate a signed JWT access token."""
    exp = datetime.now(timezone.utc) + timedelta(minutes=expires)
    return jwt.encode(
        {"sub": str(user_id), "type": "access", "exp": exp},
        _s.secret_key,
        algorithm=_s.jwt_algorithm,
    )


def create_refresh_token(
    user_id: UUID, expires: int = _s.refresh_token_expire_days
) -> str:
    """Generate a signed JWT refresh token (longer-lived)."""
    exp = datetime.now(timezone.utc) + timedelta(days=expires)
    return jwt.encode(
        {"sub": str(user_id), "type": "refresh", "exp": exp},
        _s.secret_key,
        algorithm=_s.jwt_algorithm,
    )


def verify_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT; raise AuthenticationError if invalid."""
    try:
        return jwt.decode(token, _s.secret_key, algorithms=[_s.jwt_algorithm])
    except JWTError as exc:
        raise AuthenticationError("Invalid or expired token") from exc


def refresh_access_token(refresh_token: str) -> str:
    """Issue a new access token from a valid refresh token."""
    payload = verify_token(refresh_token)
    if payload.get("type") != "refresh":
        raise AuthenticationError("Not a refresh token")
    sub = payload.get("sub")
    if not sub:
        raise AuthenticationError("Missing subject in token")
    return create_access_token(UUID(sub))


class AuthService:
    """Stateless auth service: user registration and authentication."""

    @staticmethod
    async def register_user(db: AsyncSession, email: str, password: str) -> User:
        """Create a new user; raise if email exists or password is too weak."""
        if len(password) < 8:
            raise ValidationError("Password must be at least 8 characters")
        if await db.scalar(select(User).where(User.email == email)):
            raise ResourceConflictError("A user with this email already exists")
        user = User(email=email, password_hash=hash_password(password))
        db.add(user)
        await db.commit()
        await db.refresh(user)
        logger.info("User registered: %s", email)
        return user

    @staticmethod
    async def authenticate(db: AsyncSession, email: str, password: str) -> User:
        """Return the user if credentials are valid; raise AuthenticationError otherwise."""
        user: User | None = await db.scalar(
            select(User).where(User.email == email, User.deleted_at.is_(None))
        )
        if not user or not verify_password(password, user.password_hash):
            raise AuthenticationError("Invalid credentials")
        if not user.is_active:
            raise AuthenticationError("User account is inactive")
        return user
