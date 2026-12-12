from __future__ import annotations

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.exceptions import ResourceConflictError, ResourceNotFoundError
from app.db.database import get_db
from app.db.models import ConnectionStatus, DataSource, User
from app.schemas import (
    DataSourceCreate,
    DataSourceResponse,
    DataSourceUpdate,
    PaginatedResponse,
)
from app.services.db_connectors import SchemaConnectorFactory
from app.services.encryption_service import decrypt, encrypt

router = APIRouter(prefix="/datasources", tags=["datasources"])
logger = logging.getLogger(__name__)


def _owned_ds_query(user_id: UUID):
    return select(DataSource).where(
        DataSource.user_id == user_id, DataSource.deleted_at.is_(None)
    )


@router.post("", response_model=DataSourceResponse, status_code=status.HTTP_201_CREATED)
async def create_datasource(
    body: DataSourceCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Add a new data source (connection string is encrypted at rest)."""
    existing = await db.scalar(
        _owned_ds_query(user.id).where(DataSource.name == body.name)
    )
    if existing:
        raise ResourceConflictError(f"Data source named '{body.name}' already exists")
    ds = DataSource(
        user_id=user.id,
        name=body.name,
        type=body.type,
        connection_string=encrypt(body.connection_string),
    )
    db.add(ds)
    await db.commit()
    await db.refresh(ds)
    logger.info("DataSource created: %s (%s)", ds.name, ds.id)
    return ds


@router.get("", response_model=PaginatedResponse[DataSourceResponse])
async def list_datasources(
    page: int = 1,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """List user's data sources with pagination."""
    offset = (page - 1) * limit
    base = _owned_ds_query(user.id)
    total = await db.scalar(select(func.count()).select_from(base.subquery()))
    rows = list(
        await db.scalars(
            base.order_by(DataSource.created_at.desc()).limit(limit).offset(offset)
        )
    )
    return PaginatedResponse(
        items=rows,
        total=total or 0,
        page=page,
        page_size=limit,
        has_next=(offset + limit) < (total or 0),
    )


@router.get("/{datasource_id}", response_model=DataSourceResponse)
async def get_datasource(
    datasource_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Get a single data source by ID."""
    ds = await db.scalar(_owned_ds_query(user.id).where(DataSource.id == datasource_id))
    if not ds:
        raise ResourceNotFoundError("Data source not found")
    return ds


@router.put("/{datasource_id}", response_model=DataSourceResponse)
async def update_datasource(
    datasource_id: UUID,
    body: DataSourceUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Update name, connection string, or active status."""
    ds = await db.scalar(_owned_ds_query(user.id).where(DataSource.id == datasource_id))
    if not ds:
        raise ResourceNotFoundError("Data source not found")
    if body.name is not None:
        ds.name = body.name
    if body.connection_string is not None:
        ds.connection_string = encrypt(body.connection_string)
    if body.is_active is not None:
        ds.is_active = body.is_active
    await db.commit()
    await db.refresh(ds)
    return ds


@router.delete("/{datasource_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_datasource(
    datasource_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Soft-delete a data source."""
    ds = await db.scalar(_owned_ds_query(user.id).where(DataSource.id == datasource_id))
    if not ds:
        raise ResourceNotFoundError("Data source not found")
    from datetime import datetime, timezone

    ds.deleted_at = datetime.now(timezone.utc)
    ds.is_active = False
    await db.commit()


@router.post("/{datasource_id}/test")
async def test_datasource(
    datasource_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Test the data source connection."""
    ds = await db.scalar(_owned_ds_query(user.id).where(DataSource.id == datasource_id))
    if not ds:
        raise ResourceNotFoundError("Data source not found")
    conn_str = decrypt(ds.connection_string)
    connector = SchemaConnectorFactory.get_connector(ds.type.value, conn_str)
    ok = await connector.test_connection()
    from datetime import datetime, timezone

    ds.connection_status = ConnectionStatus.connected if ok else ConnectionStatus.failed
    ds.last_connected_at = datetime.now(timezone.utc)
    await db.commit()
    return {
        "status": "connected" if ok else "failed",
        "message": "Connection test completed",
    }
