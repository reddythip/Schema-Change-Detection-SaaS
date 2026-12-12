from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base

# ── Enumerations ────────────────────────────────────────────────────────────


class UserRole(str, enum.Enum):
    admin = "admin"
    user = "user"


class DataSourceType(str, enum.Enum):
    postgres = "postgres"
    snowflake = "snowflake"
    sqlite = "sqlite"


class ConnectionStatus(str, enum.Enum):
    connected = "connected"
    failed = "failed"
    testing = "testing"


class ChangeType(str, enum.Enum):
    added = "added"
    removed = "removed"
    type_changed = "type_changed"
    nullable_changed = "nullable_changed"


class ImpactLevel(str, enum.Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"


class AlertType(str, enum.Enum):
    schema_change = "schema_change"
    connection_error = "connection_error"
    job_failed = "job_failed"


class Severity(str, enum.Enum):
    info = "info"
    warning = "warning"
    error = "error"
    critical = "critical"


class AuditAction(str, enum.Enum):
    create = "create"
    read = "read"
    update = "update"
    delete = "delete"


class AuditStatus(str, enum.Enum):
    success = "success"
    failure = "failure"


# ── Models ──────────────────────────────────────────────────────────────────


class User(Base):
    """Application user account."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole), default=UserRole.user, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    data_sources: Mapped[list[DataSource]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    alerts: Mapped[list[Alert]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"User(id={self.id}, email={self.email!r})"


class DataSource(Base):
    """External database connection owned by a user."""

    __tablename__ = "data_sources"
    __table_args__ = (
        Index("ix_ds_user_created", "user_id", "created_at"),
        Index("ix_ds_user_active", "user_id", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    type: Mapped[DataSourceType] = mapped_column(Enum(DataSourceType), nullable=False)
    connection_string: Mapped[str] = mapped_column(
        Text, nullable=False
    )  # stored encrypted
    connection_params: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_connected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    connection_status: Mapped[ConnectionStatus] = mapped_column(
        Enum(ConnectionStatus), default=ConnectionStatus.testing
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped[User] = relationship(back_populates="data_sources")
    tables: Mapped[list[Table]] = relationship(
        back_populates="data_source", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"DataSource(id={self.id}, name={self.name!r})"


class Table(Base):
    """Monitored table registered for schema checks."""

    __tablename__ = "tables"
    __table_args__ = (
        Index("ix_table_ds_name", "data_source_id", "table_name"),
        Index("ix_table_checked_active", "last_checked_at", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    data_source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("data_sources.id", ondelete="CASCADE"),
        index=True,
    )
    table_name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    schema_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_checked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True, nullable=True
    )
    check_interval: Mapped[int] = mapped_column(Integer, default=3600)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    data_source: Mapped[DataSource] = relationship(back_populates="tables")
    snapshots: Mapped[list[SchemaSnapshot]] = relationship(
        back_populates="table", cascade="all, delete-orphan"
    )
    changes: Mapped[list[SchemaChange]] = relationship(
        back_populates="table", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"Table(id={self.id}, table_name={self.table_name!r})"


class SchemaSnapshot(Base):
    """Point-in-time snapshot of a table's column schema."""

    __tablename__ = "schema_snapshots"
    __table_args__ = (
        Index("ix_snap_table_captured", "table_id", "captured_at"),
        Index("ix_snap_captured", "captured_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    table_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tables.id", ondelete="CASCADE"), index=True
    )
    schema_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    column_count: Mapped[int] = mapped_column(Integer, nullable=False)
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(
        "metadata", JSON, nullable=True
    )
    checksum: Mapped[str] = mapped_column(String(255), nullable=False)
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    table: Mapped[Table] = relationship(back_populates="snapshots")

    def __repr__(self) -> str:
        return f"SchemaSnapshot(id={self.id}, table_id={self.table_id})"


class SchemaChange(Base):
    """Detected difference between two consecutive schema snapshots."""

    __tablename__ = "schema_changes"
    __table_args__ = (
        Index("ix_change_table_detected", "table_id", "detected_at"),
        Index("ix_change_impact_detected", "impact_level", "detected_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    table_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tables.id", ondelete="CASCADE"), index=True
    )
    change_type: Mapped[ChangeType] = mapped_column(Enum(ChangeType), nullable=False)
    column_name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    old_value: Mapped[str | None] = mapped_column(String(255), nullable=True)
    new_value: Mapped[str | None] = mapped_column(String(255), nullable=True)
    old_nullable: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    new_nullable: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    impact_level: Mapped[ImpactLevel] = mapped_column(
        Enum(ImpactLevel), default=ImpactLevel.low
    )
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    table: Mapped[Table] = relationship(back_populates="changes")

    def __repr__(self) -> str:
        return f"SchemaChange(id={self.id}, column={self.column_name!r}, type={self.change_type.value})"


class Alert(Base):
    """Notification delivered to a user about a schema event."""

    __tablename__ = "alerts"
    __table_args__ = (
        Index("ix_alert_user_read", "user_id", "is_read"),
        Index("ix_alert_user_sent", "user_id", "sent_at"),
        Index("ix_alert_read_sent", "is_read", "sent_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    schema_change_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("schema_changes.id", ondelete="SET NULL"),
        nullable=True,
    )
    alert_type: Mapped[AlertType] = mapped_column(Enum(AlertType), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[Severity] = mapped_column(Enum(Severity), default=Severity.info)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    read_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user: Mapped[User] = relationship(back_populates="alerts")
    change: Mapped[SchemaChange | None] = relationship()

    def __repr__(self) -> str:
        return f"Alert(id={self.id}, severity={self.severity.value}, is_read={self.is_read})"


class AuditLog(Base):
    """Immutable audit trail of user actions."""

    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_user_ts", "user_id", "timestamp"),
        Index("ix_audit_entity", "entity_type", "entity_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    entity_type: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    action: Mapped[AuditAction] = mapped_column(Enum(AuditAction), nullable=False)
    old_values: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    new_values: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False)
    user_agent: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[AuditStatus] = mapped_column(Enum(AuditStatus), nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    def __repr__(self) -> str:
        return f"AuditLog(id={self.id}, action={self.action.value}, entity={self.entity_type!r})"
