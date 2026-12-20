"""Tests for app.core.middleware and the SchemaDetectionException hierarchy."""

from __future__ import annotations

import uuid

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from app.core import exceptions as exc_mod
from app.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ExternalServiceError,
    RateLimitError,
    ResourceConflictError,
    ResourceNotFoundError,
    SchemaDetectionException,
    ValidationError,
)
from app.core.middleware import (
    ErrorHandlingMiddleware,
    RequestIDMiddleware,
    SecurityHeadersMiddleware,
    TimingMiddleware,
)


def _build_app() -> FastAPI:
    """Mini app wired with the production middleware stack (same order as main)."""
    app = FastAPI()
    app.add_middleware(ErrorHandlingMiddleware)
    app.add_middleware(TimingMiddleware)
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)

    @app.get("/ok")
    async def ok(request: Request) -> dict[str, str]:
        return {"request_id": request.state.request_id}

    @app.get("/domain-error")
    async def domain_error() -> None:
        raise ResourceNotFoundError("widget 7 missing")

    @app.get("/custom-error")
    async def custom_error() -> None:
        raise SchemaDetectionException(
            code="CUSTOM",
            message="custom failure",
            details={"field": "x"},
            status_code=418,
        )

    @app.get("/boom")
    async def boom() -> None:
        raise RuntimeError("secret internal detail")

    return app


@pytest.fixture
def client() -> TestClient:
    # raise_server_exceptions=False so unhandled errors surface as responses.
    return TestClient(_build_app(), raise_server_exceptions=False)


def test_request_id_header_is_a_uuid_and_matches_request_state(
    client: TestClient,
) -> None:
    resp = client.get("/ok")
    assert resp.status_code == 200
    header = resp.headers["X-Request-ID"]
    assert str(uuid.UUID(header)) == header
    assert resp.json()["request_id"] == header


def test_request_ids_are_unique_per_request(client: TestClient) -> None:
    ids = {client.get("/ok").headers["X-Request-ID"] for _ in range(5)}
    assert len(ids) == 5


def test_timing_header_is_a_non_negative_number(client: TestClient) -> None:
    resp = client.get("/ok")
    assert float(resp.headers["X-Response-Time-Ms"]) >= 0


def test_security_headers_present_on_success(client: TestClient) -> None:
    headers = client.get("/ok").headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["X-XSS-Protection"] == "1; mode=block"
    assert "max-age=31536000" in headers["Strict-Transport-Security"]


def test_domain_exception_becomes_error_envelope(client: TestClient) -> None:
    resp = client.get("/domain-error")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"] == {
        "code": "RESOURCE_NOT_FOUND",
        "message": "widget 7 missing",
        "details": None,
    }
    assert body["request_id"] == resp.headers["X-Request-ID"]
    assert body["timestamp"]


def test_custom_exception_keeps_status_code_and_details(client: TestClient) -> None:
    resp = client.get("/custom-error")
    assert resp.status_code == 418
    error = resp.json()["error"]
    assert error["code"] == "CUSTOM"
    assert error["details"] == {"field": "x"}


def test_unhandled_exception_returns_generic_500_without_leaking(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level("ERROR"):
        resp = client.get("/boom")
    assert resp.status_code == 500
    body = resp.json()
    assert body["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert "secret internal detail" not in resp.text
    assert any("Unhandled exception" in r.message for r in caplog.records)


def test_error_responses_still_get_security_headers(client: TestClient) -> None:
    resp = client.get("/boom")
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert resp.headers["X-Content-Type-Options"] == "nosniff"


def test_production_app_puts_security_headers_outside_error_handling() -> None:
    from app.main import app as prod_app

    order = [m.cls for m in prod_app.user_middleware]  # outermost first
    assert order.index(SecurityHeadersMiddleware) < order.index(ErrorHandlingMiddleware)


@pytest.mark.parametrize(
    ("exc_cls", "code", "status"),
    [
        (AuthenticationError, "AUTHENTICATION_ERROR", 401),
        (AuthorizationError, "AUTHORIZATION_ERROR", 403),
        (ResourceNotFoundError, "RESOURCE_NOT_FOUND", 404),
        (ResourceConflictError, "RESOURCE_CONFLICT", 409),
        (ValidationError, "VALIDATION_ERROR", 400),
        (ExternalServiceError, "EXTERNAL_SERVICE_ERROR", 503),
        (exc_mod.DatabaseError, "DATABASE_ERROR", 500),
        (RateLimitError, "RATE_LIMIT_ERROR", 429),
    ],
)
def test_exception_subclasses_map_to_code_and_status(
    exc_cls: type[SchemaDetectionException], code: str, status: int
) -> None:
    exc = exc_cls()
    assert exc.code == code
    assert exc.status_code == status
    assert exc.message
    assert exc.details is None


def test_exception_subclass_accepts_custom_message() -> None:
    assert AuthenticationError("bad token").message == "bad token"
