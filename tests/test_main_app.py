"""Tests for the app-level endpoints and exception handlers in app.main."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app import main
from app.core.exceptions import ResourceNotFoundError


def _request(request_id: str | None = "req-1") -> Any:
    state = (
        SimpleNamespace()
        if request_id is None
        else SimpleNamespace(request_id=request_id)
    )
    return SimpleNamespace(state=state, method="GET", url=SimpleNamespace(path="/x"))


def _body(response: Any) -> dict[str, Any]:
    return json.loads(response.body)


def test_health_and_root_endpoints(client: TestClient) -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["version"] == main._s.app_version

    root = client.get("/")
    assert root.status_code == 200
    assert root.json()["health"] == "/health"
    assert root.json()["docs"] == "/docs"


@pytest.mark.asyncio
async def test_schema_exception_handler_uses_exception_status_and_code() -> None:
    exc = ResourceNotFoundError("Table 7 not found")
    response = await main.schema_exception_handler(_request(), exc)

    body = _body(response)
    assert response.status_code == 404
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert body["error"]["message"] == "Table 7 not found"
    assert body["request_id"] == "req-1"
    assert "timestamp" in body


@pytest.mark.asyncio
async def test_http_exception_handler_wraps_detail_in_error_envelope() -> None:
    response = await main.http_exception_handler(_request(), HTTPException(403, "nope"))

    body = _body(response)
    assert response.status_code == 403
    assert body["error"] == {"code": "HTTP_ERROR", "message": "nope", "details": None}


@pytest.mark.asyncio
async def test_generic_exception_handler_hides_internal_message() -> None:
    response = await main.generic_exception_handler(
        _request(None), RuntimeError("secret detail")
    )

    body = _body(response)
    assert response.status_code == 500
    assert body["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert "secret detail" not in json.dumps(body)
    # No request id on the request state falls back to an empty string.
    assert body["request_id"] == ""


class _FakeConn:
    async def __aenter__(self) -> "_FakeConn":
        return self

    async def __aexit__(self, *exc: object) -> None:
        return None

    async def execute(self, _stmt: Any) -> None:
        return None


class _FakeEngine:
    def __init__(self, fail: bool) -> None:
        self._fail = fail

    def connect(self) -> _FakeConn:
        if self._fail:
            raise RuntimeError("db down")
        return _FakeConn()


class _FakeRedis:
    def __init__(self, fail: bool) -> None:
        self._fail = fail

    async def ping(self) -> None:
        if self._fail:
            raise ConnectionError("redis down")

    async def close(self) -> None:
        return None


def _patch_dependencies(
    monkeypatch: pytest.MonkeyPatch, db_fail: bool, redis_fail: bool
) -> None:
    import redis.asyncio as aioredis

    monkeypatch.setattr(main, "engine", _FakeEngine(db_fail))
    monkeypatch.setattr(aioredis, "from_url", lambda *a, **k: _FakeRedis(redis_fail))


@pytest.mark.asyncio
async def test_health_detailed_ok_when_all_components_up(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_dependencies(monkeypatch, db_fail=False, redis_fail=False)

    result = await main.health_detailed()

    assert result["status"] == "ok"
    assert result["components"] == {"database": "ok", "redis": "ok"}


@pytest.mark.asyncio
async def test_health_detailed_degraded_when_database_down(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_dependencies(monkeypatch, db_fail=True, redis_fail=False)

    result = await main.health_detailed()

    assert result["status"] == "degraded"
    assert result["components"]["database"].startswith("error:")
    assert result["components"]["redis"] == "ok"


@pytest.mark.asyncio
async def test_health_detailed_degraded_when_redis_down(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_dependencies(monkeypatch, db_fail=False, redis_fail=True)

    result = await main.health_detailed()

    assert result["status"] == "degraded"
    assert result["components"]["database"] == "ok"
    assert result["components"]["redis"].startswith("error:")
