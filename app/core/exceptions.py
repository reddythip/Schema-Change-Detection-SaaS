from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SchemaDetectionException(Exception):
    """Base application exception carrying a machine-readable error code."""

    code: str
    message: str
    details: dict[str, Any] | None = field(default=None)
    status_code: int = field(default=400)


class AuthenticationError(SchemaDetectionException):
    def __init__(self, message: str = "Authentication failed") -> None:
        super().__init__("AUTHENTICATION_ERROR", message, status_code=401)


class AuthorizationError(SchemaDetectionException):
    def __init__(self, message: str = "Forbidden") -> None:
        super().__init__("AUTHORIZATION_ERROR", message, status_code=403)


class ResourceNotFoundError(SchemaDetectionException):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__("RESOURCE_NOT_FOUND", message, status_code=404)


class ResourceConflictError(SchemaDetectionException):
    def __init__(self, message: str = "Resource already exists") -> None:
        super().__init__("RESOURCE_CONFLICT", message, status_code=409)


class ValidationError(SchemaDetectionException):
    def __init__(self, message: str = "Validation error") -> None:
        super().__init__("VALIDATION_ERROR", message, status_code=400)


class ExternalServiceError(SchemaDetectionException):
    def __init__(self, message: str = "External service unavailable") -> None:
        super().__init__("EXTERNAL_SERVICE_ERROR", message, status_code=503)


class DatabaseError(SchemaDetectionException):
    def __init__(self, message: str = "Database error") -> None:
        super().__init__("DATABASE_ERROR", message, status_code=500)


class RateLimitError(SchemaDetectionException):
    def __init__(self, message: str = "Too many requests") -> None:
        super().__init__("RATE_LIMIT_ERROR", message, status_code=429)
