from __future__ import annotations

import os

from cryptography.fernet import Fernet, InvalidToken

from app.core.exceptions import ValidationError

_DEV_ENCRYPTION_KEY = "YTHLKuuoP6fR9IlLLeDWAOAlas8OJW00n3BnBzMrgmo="


def _fernet() -> Fernet:
    key = os.environ.get("ENCRYPTION_KEY", "")
    if not key:
        key = _DEV_ENCRYPTION_KEY
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt(plaintext: str) -> str:
    """Encrypt a plain-text string with Fernet symmetric encryption."""
    return _fernet().encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    """Decrypt a Fernet-encrypted string; raise ValidationError if token is invalid."""
    try:
        return _fernet().decrypt(ciphertext.encode()).decode()
    except InvalidToken as exc:
        raise ValidationError(
            "Failed to decrypt value — token is invalid or key mismatch"
        ) from exc
