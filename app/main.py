from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, cast

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.exceptions import SchemaDetectionException
from app.core.logging import setup_logging
from app.core.middleware import (
    ErrorHandlingMiddleware,
    RequestIDMiddleware,
    SecurityHeadersMiddleware,
    TimingMiddleware,
)
from app.core.settings import get_settings
from app.db.database import engine, init_db
from app.routes import alerts, auth, changes, datasources, schema, tables

_s = get_settings()
setup_logging(_s.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: initialise database. Shutdown: dispose connection pool."""
    logger.info("Starting Schema Detection API v%s", _s.app_version)
    await init_db()
    yield
    await engine.dispose()
    logger.info("Schema Detection API shut down cleanly")


app = FastAPI(
    title=_s.app_name,
    version=_s.app_version,
    description="Schema Change Detection SaaS — monitor and alert on database schema drift.",
    openapi_url="/api/v1/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── Middleware (applied in LIFO order — last added = outermost) ──────────────

app.add_middleware(ErrorHandlingMiddleware)
app.add_middleware(TimingMiddleware)
app.add_middleware(RequestIDMiddleware)
# Outside ErrorHandling so error envelopes also carry the security headers.
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _s.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
    max_age=3600,
)

# ── Routers ──────────────────────────────────────────────────────────────────

PREFIX = _s.api_prefix

app.include_router(auth.router, prefix=PREFIX)
app.include_router(datasources.router, prefix=PREFIX)
app.include_router(tables.router, prefix=PREFIX)
app.include_router(schema.router, prefix=PREFIX)
app.include_router(changes.router, prefix=PREFIX)
app.include_router(alerts.router, prefix=PREFIX)


# ── Exception handlers ────────────────────────────────────────────────────────


@app.exception_handler(SchemaDetectionException)
async def schema_exception_handler(request: Request, exc: SchemaDetectionException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {"code": exc.code, "message": exc.message, "details": exc.details},
            "request_id": getattr(request.state, "request_id", ""),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {"code": "HTTP_ERROR", "message": exc.detail, "details": None},
            "request_id": getattr(request.state, "request_id", ""),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred.",
                "details": None,
            },
            "request_id": getattr(request.state, "request_id", ""),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    )


# ── Health endpoints ──────────────────────────────────────────────────────────


@app.get("/health", tags=["health"])
async def health():
    """Basic liveness probe."""
    return {
        "status": "ok",
        "version": _s.app_version,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/health/detailed", tags=["health"])
async def health_detailed() -> dict[str, Any]:
    """Detailed readiness probe — checks DB and Redis connectivity."""
    from sqlalchemy import text

    components: dict[str, str] = {}

    # Database
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        components["database"] = "ok"
    except Exception as exc:
        components["database"] = f"error: {exc}"

    # Redis
    try:
        import redis.asyncio as aioredis  # type: ignore[import-untyped]

        r: Any = cast(Any, aioredis).from_url(_s.redis_url, socket_connect_timeout=2)
        await r.ping()
        await r.close()
        components["redis"] = "ok"
    except Exception as exc:
        components["redis"] = f"error: {exc}"

    overall = "ok" if all(v == "ok" for v in components.values()) else "degraded"
    return {"status": overall, "version": _s.app_version, "components": components}


@app.get("/", tags=["info"])
async def root():
    """API root — links to documentation."""
    return {
        "name": _s.app_name,
        "version": _s.app_version,
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/health",
    }
