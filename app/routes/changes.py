from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.exceptions import AuthorizationError, ResourceNotFoundError
from app.db.database import get_db
from app.db.models import DataSource, SchemaChange, Table, User
from app.schemas import ChangeSummary, SchemaChangeResponse

router = APIRouter(prefix="/changes", tags=["changes"])
logger = logging.getLogger(__name__)


def _user_changes_query(user: User, hours: int):
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    return (
        select(SchemaChange)
        .join(Table, SchemaChange.table_id == Table.id)
        .join(DataSource, Table.data_source_id == DataSource.id)
        .where(DataSource.user_id == user.id, SchemaChange.detected_at >= since)
    )


@router.get("", response_model=list[SchemaChangeResponse])
async def list_changes(
    hours: int = 24,
    limit: int = 50,
    offset: int = 0,
    change_type: str | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Return all schema changes accessible by the user in the last N hours."""
    q = _user_changes_query(user, hours)
    if change_type:
        q = q.where(SchemaChange.change_type == change_type)
    rows = list(
        await db.scalars(
            q.order_by(desc(SchemaChange.detected_at)).limit(limit).offset(offset)
        )
    )
    return rows


@router.get("/recent", response_model=list[SchemaChangeResponse])
async def recent_changes(
    hours: int = 24,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Shortcut: last N changes across all user's tables."""
    rows = list(
        await db.scalars(
            _user_changes_query(user, hours)
            .order_by(desc(SchemaChange.detected_at))
            .limit(limit)
        )
    )
    return rows


@router.get("/table/{table_id}", response_model=list[SchemaChangeResponse])
async def changes_for_table(
    table_id: UUID,
    hours: int = 24,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Schema changes for a specific table."""
    tbl = await db.scalar(
        select(Table).where(Table.id == table_id, Table.deleted_at.is_(None))
    )
    if not tbl:
        raise ResourceNotFoundError("Table not found")
    ds = await db.scalar(select(DataSource).where(DataSource.id == tbl.data_source_id))
    if not ds or ds.user_id != user.id:
        raise AuthorizationError("Not your table")
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    rows = list(
        await db.scalars(
            select(SchemaChange)
            .where(SchemaChange.table_id == tbl.id, SchemaChange.detected_at >= since)
            .order_by(desc(SchemaChange.detected_at))
            .limit(limit)
            .offset(offset)
        )
    )
    return rows


@router.get("/table/{table_id}/summary", response_model=ChangeSummary)
async def change_summary(
    table_id: UUID,
    hours: int = 24,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Summarised change stats for a table."""
    tbl = await db.scalar(
        select(Table).where(Table.id == table_id, Table.deleted_at.is_(None))
    )
    if not tbl:
        raise ResourceNotFoundError("Table not found")
    ds = await db.scalar(select(DataSource).where(DataSource.id == tbl.data_source_id))
    if not ds or ds.user_id != user.id:
        raise AuthorizationError("Not your table")
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    changes = list(
        await db.scalars(
            select(SchemaChange)
            .where(SchemaChange.table_id == tbl.id, SchemaChange.detected_at >= since)
            .order_by(desc(SchemaChange.detected_at))
        )
    )
    summary = {
        "added": sum(1 for c in changes if c.change_type.value == "added"),
        "removed": sum(1 for c in changes if c.change_type.value == "removed"),
        "type_changed": sum(
            1 for c in changes if c.change_type.value == "type_changed"
        ),
        "nullable_changed": sum(
            1 for c in changes if c.change_type.value == "nullable_changed"
        ),
    }
    change_responses = [SchemaChangeResponse.model_validate(c) for c in changes]
    return ChangeSummary(
        table_name=tbl.table_name,
        total_changes=len(changes),
        changes=change_responses,
        summary=summary,
    )
