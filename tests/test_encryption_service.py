"""Unit tests for the Fernet-based encryption service."""

from __future__ import annotations

import pytest
from cryptography.fernet import Fernet

from app.core.exceptions import ValidationError
from app.services import encryption_service
from app.services.encryption_service import decrypt, encrypt


@pytest.fixture(autouse=True)
def _clean_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """Start every test from the dev-key fallback."""
    monkeypatch.delenv("ENCRYPTION_KEY", raising=False)


class TestRoundTrip:
    @pytest.mark.parametrize(
        "plaintext",
        ["", "s3cr3t", "p@ss w0rd with spaces", "ünïcödé ✓ 日本語", "x" * 10_000],
    )
    def test_round_trip_with_dev_key(self, plaintext: str) -> None:
        assert decrypt(encrypt(plaintext)) == plaintext

    def test_round_trip_with_custom_key(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ENCRYPTION_KEY", Fernet.generate_key().decode())
        assert decrypt(encrypt("hello")) == "hello"

    def test_ciphertext_is_not_plaintext(self) -> None:
        token = encrypt("hunter2")
        assert "hunter2" not in token
        assert token != "hunter2"

    def test_encryption_is_non_deterministic(self) -> None:
        # Fernet embeds a random IV/timestamp, so tokens differ but both decrypt.
        a, b = encrypt("same"), encrypt("same")
        assert a != b
        assert decrypt(a) == decrypt(b) == "same"


class TestKeySelection:
    def test_empty_env_key_falls_back_to_dev_key(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("ENCRYPTION_KEY", "")
        token = encrypt("data")
        monkeypatch.delenv("ENCRYPTION_KEY")
        assert decrypt(token) == "data"
        # And the token really was produced with the dev key.
        dev = Fernet(encryption_service._DEV_ENCRYPTION_KEY.encode())
        assert dev.decrypt(token.encode()).decode() == "data"

    def test_env_key_is_used_when_set(self, monkeypatch: pytest.MonkeyPatch) -> None:
        key = Fernet.generate_key()
        monkeypatch.setenv("ENCRYPTION_KEY", key.decode())
        assert Fernet(key).decrypt(encrypt("data").encode()).decode() == "data"

    def test_invalid_env_key_raises(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ENCRYPTION_KEY", "not-a-valid-fernet-key")
        with pytest.raises(ValueError):
            encrypt("data")


class TestDecryptFailures:
    def test_wrong_key_raises_validation_error(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        token = encrypt("secret")  # dev key
        monkeypatch.setenv("ENCRYPTION_KEY", Fernet.generate_key().decode())
        with pytest.raises(ValidationError):
            decrypt(token)

    @pytest.mark.parametrize("bad", ["", "garbage", "gAAAAAB-not-a-real-token"])
    def test_malformed_token_raises_validation_error(self, bad: str) -> None:
        with pytest.raises(ValidationError):
            decrypt(bad)

    def test_tampered_token_raises_validation_error(self) -> None:
        token = encrypt("secret")
        tampered = token[:-4] + ("AAAA" if not token.endswith("AAAA") else "BBBB")
        with pytest.raises(ValidationError):
            decrypt(tampered)

    def test_error_chains_original_exception(self) -> None:
        with pytest.raises(ValidationError) as exc_info:
            decrypt("garbage")
        assert exc_info.value.__cause__ is not None
