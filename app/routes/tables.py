from __future__ import annotations

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.exceptions import (
    AuthorizationError,
    ResourceConflictError,
    ResourceNotFoundError,
)
from app.db.database import get_db
from app.db.models import DataSource, Table, User
from app.schemas import PaginatedResponse, TableCreate, TableResponse, TableUpdate
from app.services.scheduler import run_table_schema_check

router = APIRouter(prefix="/tables", tags=["tables"])
logger = logging.getLogger(__name__)


async def _get_owned_table(db: AsyncSession, table_id: UUID, user: User) -> Table:
    """Get a table owned by the user via its data source; raise 404/403 if missing."""
    tbl = await db.scalar(
        select(Table).where(Table.id == table_id, Table.deleted_at.is_(None))
    )
    if not tbl:
        raise ResourceNotFoundError("Table not found")
    ds = await db.scalar(select(DataSource).where(DataSource.id == tbl.data_source_id))
    if not ds or ds.user_id != user.id:
        raise AuthorizationError("Not your table")
    return tbl


@router.post("", response_model=TableResponse, status_code=status.HTTP_201_CREATED)
async def register_table(
    body: TableCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Register a table under an owned data source for schema monitoring."""
    ds = await db.scalar(
        select(DataSource).where(
            DataSource.id == body.data_source_id,
            DataSource.user_id == user.id,
            DataSource.deleted_at.is_(None),
        )
    )
    if not ds:
        raise ResourceNotFoundError("Data source not found")
    dup = await db.scalar(
        select(Table).where(
            Table.data_source_id == ds.id,
            Table.table_name == body.table_name,
            Table.deleted_at.is_(None),
        )
    )
    if dup:
        raise ResourceConflictError(f"Table '{body.table_name}' already registered")
    tbl = Table(data_source_id=ds.id, table_name=body.table_name)
    db.add(tbl)
    await db.commit()
    await db.refresh(tbl)
    logger.info("Table registered: %s (%s)", tbl.table_name, tbl.id)
    return tbl


@router.get("", response_model=PaginatedResponse[TableResponse])
async def list_tables(
    data_source_id: UUID | None = None,
    page: int = 1,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """List tables, optionally filtered by data source."""
    q = (
        select(Table)
        .join(DataSource, Table.data_source_id == DataSource.id)
        .where(DataSource.user_id == user.id, Table.deleted_at.is_(None))
    )
    if data_source_id:
        q = q.where(Table.data_source_id == data_source_id)
    total = await db.scalar(select(func.count()).select_from(q.subquery()))
    offset = (page - 1) * limit
    rows = list(
        await db.scalars(
            q.order_by(Table.created_at.desc()).limit(limit).offset(offset)
        )
    )
    return PaginatedResponse(
        items=rows,
        total=total or 0,
        page=page,
        page_size=limit,
        has_next=(offset + limit) < (total or 0),
    )


@router.get("/{table_id}", response_model=TableResponse)
async def get_table(
    table_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Get a single registered table."""
    return await _get_owned_table(db, table_id, user)


@router.put("/{table_id}", response_model=TableResponse)
async def update_table(
    table_id: UUID,
    body: TableUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Update table metadata or check interval."""
    tbl = await _get_owned_table(db, table_id, user)
    if body.table_name is not None:
        tbl.table_name = body.table_name
    if body.check_interval is not None:
        tbl.check_interval = body.check_interval
    if body.description is not None:
        tbl.description = body.description
    await db.commit()
    await db.refresh(tbl)
    return tbl


@router.delete("/{table_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_table(
    table_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Soft-delete a registered table."""
    tbl = await _get_owned_table(db, table_id, user)
    from datetime import datetime, timezone

    tbl.deleted_at = datetime.now(timezone.utc)
    tbl.is_active = False
    await db.commit()


@router.post("/{table_id}/check-now")
async def check_table_now(
    table_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict[str, str | int]:
    """Run a schema check immediately for a single table."""
    tbl = await _get_owned_table(db, table_id, user)
    changes: int = await run_table_schema_check(str(tbl.id))
    logger.info(
        "Manual schema check completed for table %s with %d change(s)", tbl.id, changes
    )
    return {
        "message": "Schema check completed",
        "table_id": str(tbl.id),
        "changes_detected": changes,
    }
