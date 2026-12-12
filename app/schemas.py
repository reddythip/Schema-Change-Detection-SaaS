from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, Literal, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

T = TypeVar("T")


# ── Shared ────────────────────────────────────────────────────────────────────


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: dict[str, Any] | None = None


class ErrorResponse(BaseModel):
    error: ErrorDetail
    request_id: str
    timestamp: datetime


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    has_next: bool


# ── Auth ──────────────────────────────────────────────────────────────────────


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    email: EmailStr
    role: str
    created_at: datetime
    is_active: bool


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class RefreshResponse(BaseModel):
    access_token: str
    expires_in: int


# ── Data sources ──────────────────────────────────────────────────────────────


class DataSourceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    type: Literal["postgres", "snowflake", "sqlite"]
    connection_string: str = Field(min_length=1)


class DataSourceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    connection_string: str | None = None
    is_active: bool | None = None


class DataSourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    user_id: UUID
    name: str
    type: str
    is_active: bool
    last_connected_at: datetime | None
    connection_status: str
    created_at: datetime


# ── Tables ────────────────────────────────────────────────────────────────────


class TableCreate(BaseModel):
    data_source_id: UUID
    table_name: str = Field(min_length=1, max_length=255)


class TableUpdate(BaseModel):
    table_name: str | None = Field(default=None, min_length=1, max_length=255)
    check_interval: int | None = Field(default=None, ge=60)
    description: str | None = None


class TableResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    data_source_id: UUID
    table_name: str
    schema_name: str | None
    is_active: bool
    last_checked_at: datetime | None
    check_interval: int
    created_at: datetime


# ── Schema ────────────────────────────────────────────────────────────────────


class SchemaSnapshotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
    id: UUID
    table_id: UUID
    schema_data: dict[str, Any] = Field(
        validation_alias="schema_json",
        serialization_alias="schema_json",
    )
    column_count: int
    captured_at: datetime


class SnapshotCompareResponse(BaseModel):
    old_snapshot: SchemaSnapshotResponse | None
    new_snapshot: SchemaSnapshotResponse
    changes: list[dict[str, Any]]


# ── Changes ───────────────────────────────────────────────────────────────────


class SchemaChangeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    table_id: UUID
    change_type: str
    column_name: str
    old_value: str | None
    new_value: str | None
    impact_level: str
    detected_at: datetime


class ChangeSummary(BaseModel):
    table_name: str
    total_changes: int
    changes: list[SchemaChangeResponse]
    summary: dict[str, int]


# ── Alerts ────────────────────────────────────────────────────────────────────


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    user_id: UUID
    alert_type: str
    title: str
    message: str
    severity: str
    is_read: bool
    sent_at: datetime


class AlertUpdate(BaseModel):
    is_read: bool


class AlertList(BaseModel):
    items: list[AlertResponse]
    total: int
    page: int
    page_size: int
    has_next: bool
    unread_count: int
