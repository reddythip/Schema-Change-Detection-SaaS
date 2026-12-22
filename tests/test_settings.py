"""Tests for app.core.settings.Settings and get_settings caching."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.settings import Settings, get_settings


def _clean(monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove any env vars that would influence Settings defaults."""
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)


def _settings() -> Settings:
    # Ignore any local .env file so tests are hermetic.
    return Settings(_env_file=None)


def test_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    _clean(monkeypatch)
    s = _settings()
    assert s.environment == "development"
    assert s.api_prefix == "/api/v1"
    assert s.jwt_algorithm == "HS256"
    assert s.access_token_expire_minutes == 30
    assert s.refresh_token_expire_days == 7
    assert s.database_pool_pre_ping is True
    assert s.scheduler_enabled is True
    assert s.encryption_key == ""


def test_env_vars_override_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    _clean(monkeypatch)
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///x.db")
    monkeypatch.setenv("SCHEDULER_INTERVAL", "120")
    monkeypatch.setenv("SCHEDULER_ENABLED", "false")
    monkeypatch.setenv("ENVIRONMENT", "production")
    s = _settings()
    assert s.database_url == "sqlite+aiosqlite:///x.db"
    assert s.scheduler_interval == 120
    assert s.scheduler_enabled is False
    assert s.environment == "production"


def test_env_var_names_are_case_insensitive(monkeypatch: pytest.MonkeyPatch) -> None:
    _clean(monkeypatch)
    monkeypatch.setenv("log_level", "DEBUG")
    assert _settings().log_level == "DEBUG"


def test_invalid_environment_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    _clean(monkeypatch)
    monkeypatch.setenv("ENVIRONMENT", "qa")
    with pytest.raises(ValidationError):
        _settings()


def test_non_numeric_int_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    _clean(monkeypatch)
    monkeypatch.setenv("BCRYPT_ROUNDS", "many")
    with pytest.raises(ValidationError):
        _settings()


def test_get_settings_is_cached() -> None:
    assert get_settings() is get_settings()
