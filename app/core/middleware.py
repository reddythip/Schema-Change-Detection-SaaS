from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timezone

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.core.exceptions import SchemaDetectionException
from app.core.request_context import request_id_ctx_var

logger = logging.getLogger(__name__)


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Attach a unique UUID to every request; return it as X-Request-ID."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint):
        req_id = str(uuid.uuid4())
        request_id_ctx_var.set(req_id)
        request.state.request_id = req_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        return response


class TimingMiddleware(BaseHTTPMiddleware):
    """Record response time in milliseconds as X-Response-Time-Ms."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint):
        t0 = time.perf_counter()
        response = await call_next(request)
        ms = round((time.perf_counter() - t0) * 1000, 2)
        response.headers["X-Response-Time-Ms"] = str(ms)
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Apply standard security response headers."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
        return response


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """Convert unhandled exceptions into standardised JSON error envelopes."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint):
        req_id = getattr(request.state, "request_id", "")
        try:
            return await call_next(request)
        except SchemaDetectionException as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={
                    "error": {
                        "code": exc.code,
                        "message": exc.message,
                        "details": exc.details,
                    },
                    "request_id": req_id,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                },
            )
        except Exception:
            logger.exception(
                "Unhandled exception in middleware", extra={"request_id": req_id}
            )
            return JSONResponse(
                status_code=500,
                content={
                    "error": {
                        "code": "INTERNAL_SERVER_ERROR",
                        "message": "An unexpected error occurred.",
                        "details": None,
                    },
                    "request_id": req_id,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                },
            )
