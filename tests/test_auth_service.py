"""Unit tests for password hashing, JWT handling and AuthService."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi.security import HTTPAuthorizationCredentials
from jose import jwt  # type: ignore[import-untyped]

from app.core.dependencies import get_current_user
from app.core.exceptions import (
    AuthenticationError,
    ResourceConflictError,
    ValidationError,
)
from app.db.models import User
from app.services import auth_service
from app.services.auth_service import (
    AuthService,
    create_access_token,
    create_refresh_token,
    hash_password,
    refresh_access_token,
    verify_password,
    verify_token,
)

_settings = auth_service._s


def _sign(claims: dict, key: str | None = None) -> str:
    return jwt.encode(
        claims, key or _settings.secret_key, algorithm=_settings.jwt_algorithm
    )


def _seconds_until_expiry(token: str) -> float:
    return verify_token(token)["exp"] - datetime.now(timezone.utc).timestamp()


def _db(found: User | None) -> MagicMock:
    """Fake AsyncSession whose single lookup returns ``found``."""
    db = MagicMock()
    db.scalar = AsyncMock(return_value=found)
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    return db


class TestPasswordHashing:
    def test_hash_verifies_and_hides_password(self) -> None:
        hashed = hash_password("correct horse")
        assert "correct horse" not in hashed
        assert verify_password("correct horse", hashed)

    def test_wrong_password_is_rejected(self) -> None:
        assert not verify_password("wrong horse", hash_password("correct horse"))

    def test_hashes_are_salted(self) -> None:
        assert hash_password("same-password") != hash_password("same-password")


class TestTokens:
    def test_access_token_claims_and_lifetime(self) -> None:
        user_id = uuid4()
        token = create_access_token(user_id)
        payload = verify_token(token)
        assert payload["sub"] == str(user_id)
        assert payload["type"] == "access"
        lifetime = _settings.access_token_expire_minutes * 60
        assert _seconds_until_expiry(token) == pytest.approx(lifetime, abs=5)

    def test_refresh_token_claims_and_lifetime(self) -> None:
        user_id = uuid4()
        token = create_refresh_token(user_id)
        payload = verify_token(token)
        assert payload["sub"] == str(user_id)
        assert payload["type"] == "refresh"
        lifetime = timedelta(days=_settings.refresh_token_expire_days).total_seconds()
        assert _seconds_until_expiry(token) == pytest.approx(lifetime, abs=5)

    @pytest.mark.parametrize("factory", [create_access_token, create_refresh_token])
    def test_expired_token_is_rejected(self, factory) -> None:
        with pytest.raises(AuthenticationError):
            verify_token(factory(uuid4(), expires=-1))

    def test_token_signed_with_other_key_is_rejected(self) -> None:
        token = _sign({"sub": str(uuid4()), "type": "access"}, key="x" * 40)
        with pytest.raises(AuthenticationError):
            verify_token(token)

    def test_garbage_token_is_rejected(self) -> None:
        with pytest.raises(AuthenticationError):
            verify_token("not.a.jwt")


class TestRefresh:
    def test_refresh_token_yields_access_token_for_same_user(self) -> None:
        user_id = uuid4()
        payload = verify_token(refresh_access_token(create_refresh_token(user_id)))
        assert payload["sub"] == str(user_id)
        assert payload["type"] == "access"

    def test_access_token_cannot_be_used_to_refresh(self) -> None:
        with pytest.raises(AuthenticationError, match="Not a refresh token"):
            refresh_access_token(create_access_token(uuid4()))

    def test_refresh_without_subject_is_rejected(self) -> None:
        with pytest.raises(AuthenticationError, match="Missing subject"):
            refresh_access_token(_sign({"type": "refresh"}))


class TestCurrentUser:
    @pytest.mark.asyncio
    async def test_refresh_token_is_not_accepted_as_access_token(self) -> None:
        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials=create_refresh_token(uuid4())
        )
        db = _db(User(email="a@example.com"))
        with pytest.raises(AuthenticationError, match="not an access token"):
            await get_current_user(credentials, db)
        db.scalar.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_non_uuid_subject_is_rejected_without_db_lookup(self) -> None:
        token = _sign({"sub": "not-a-uuid", "type": "access"})
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        db = _db(None)
        with pytest.raises(AuthenticationError, match="Invalid token subject"):
            await get_current_user(credentials, db)
        db.scalar.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_missing_subject_is_rejected(self) -> None:
        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials=_sign({"type": "access"})
        )
        with pytest.raises(AuthenticationError, match="Invalid token payload"):
            await get_current_user(credentials, _db(None))

    @pytest.mark.asyncio
    async def test_unknown_or_inactive_user_is_rejected(self) -> None:
        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials=create_access_token(uuid4())
        )
        with pytest.raises(AuthenticationError, match="not found or inactive"):
            await get_current_user(credentials, _db(None))

    @pytest.mark.asyncio
    async def test_valid_access_token_returns_user(self) -> None:
        user = User(email="a@example.com")
        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials=create_access_token(uuid4())
        )
        assert await get_current_user(credentials, _db(user)) is user


class TestRegisterUser:
    @pytest.mark.asyncio
    async def test_stores_hash_not_plaintext(self) -> None:
        db = _db(None)
        user = await AuthService.register_user(db, "a@example.com", "longenough")
        assert user.email == "a@example.com"
        assert user.password_hash != "longenough"
        assert verify_password("longenough", user.password_hash)
        db.add.assert_called_once_with(user)
        db.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_short_password_is_rejected(self) -> None:
        db = _db(None)
        with pytest.raises(ValidationError):
            await AuthService.register_user(db, "a@example.com", "7chars!")
        db.add.assert_not_called()

    @pytest.mark.asyncio
    async def test_duplicate_email_is_rejected(self) -> None:
        db = _db(User(email="a@example.com"))
        with pytest.raises(ResourceConflictError):
            await AuthService.register_user(db, "a@example.com", "longenough")
        db.add.assert_not_called()


class TestAuthenticate:
    @staticmethod
    def _user(is_active: bool = True) -> User:
        return User(
            email="a@example.com",
            password_hash=hash_password("longenough"),
            is_active=is_active,
        )

    @pytest.mark.asyncio
    async def test_valid_credentials_return_user(self) -> None:
        user = self._user()
        db = _db(user)
        assert await AuthService.authenticate(db, "a@example.com", "longenough") is user

    @pytest.mark.asyncio
    async def test_unknown_email_and_wrong_password_look_identical(self) -> None:
        errors = []
        for db in (_db(None), _db(self._user())):
            with pytest.raises(AuthenticationError) as exc_info:
                await AuthService.authenticate(db, "a@example.com", "wrong-password")
            errors.append(exc_info.value.message)
        assert errors[0] == errors[1]

    @pytest.mark.asyncio
    async def test_inactive_user_is_rejected(self) -> None:
        db = _db(self._user(is_active=False))
        with pytest.raises(AuthenticationError, match="inactive"):
            await AuthService.authenticate(db, "a@example.com", "longenough")
