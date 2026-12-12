from __future__ import annotations

import hashlib
import json
import logging
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.exceptions import AuthorizationError, ResourceNotFoundError
from app.db.database import get_db
from app.db.models import DataSource, SchemaSnapshot, Table, User
from app.schemas import SchemaSnapshotResponse, SnapshotCompareResponse
from app.services.db_connectors import SchemaConnectorFactory
from app.services.encryption_service import decrypt
from app.services.schema_comparator import SchemaComparator

router = APIRouter(prefix="/schema", tags=["schema"])
logger = logging.getLogger(__name__)


async def _resolve_table(
    db: AsyncSession, table_id: UUID, user: User
) -> tuple[Table, DataSource]:
    tbl = await db.scalar(
        select(Table).where(Table.id == table_id, Table.deleted_at.is_(None))
    )
    if not tbl:
        raise ResourceNotFoundError("Table not found")
    ds = await db.scalar(select(DataSource).where(DataSource.id == tbl.data_source_id))
    if not ds or ds.user_id != user.id:
        raise AuthorizationError("Not your table")
    return tbl, ds


@router.post(
    "/capture",
    response_model=SchemaSnapshotResponse,
    status_code=status.HTTP_201_CREATED,
)
async def capture_schema(
    table_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Capture the current schema snapshot for a single table."""
    tbl, ds = await _resolve_table(db, table_id, user)
    conn_str = decrypt(ds.connection_string)
    schema = await SchemaConnectorFactory.fetch_schema(
        ds.type.value, conn_str, tbl.table_name
    )
    checksum = hashlib.md5(
        json.dumps(schema, sort_keys=True).encode()
    ).hexdigest()  # nosec
    snap = SchemaSnapshot(
        table_id=tbl.id, schema_json=schema, column_count=len(schema), checksum=checksum
    )
    db.add(snap)
    await db.commit()
    await db.refresh(snap)
    logger.info("Schema captured for table %s", tbl.table_name)
    return snap


@router.post("/capture-bulk")
async def capture_bulk(
    data_source_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Capture schemas for all tables in a data source."""
    ds = await db.scalar(
        select(DataSource).where(
            DataSource.id == data_source_id,
            DataSource.user_id == user.id,
            DataSource.deleted_at.is_(None),
        )
    )
    if not ds:
        raise ResourceNotFoundError("Data source not found")
    tables = list(
        await db.scalars(
            select(Table).where(
                Table.data_source_id == ds.id,
                Table.is_active.is_(True),
                Table.deleted_at.is_(None),
            )
        )
    )
    conn_str = decrypt(ds.connection_string)
    total = len(tables)
    ok = 0
    errors: list[dict[str, str]] = []
    for tbl in tables:
        try:
            schema = await SchemaConnectorFactory.fetch_schema(
                ds.type.value, conn_str, tbl.table_name
            )
            checksum = hashlib.md5(
                json.dumps(schema, sort_keys=True).encode()
            ).hexdigest()  # nosec
            snap = SchemaSnapshot(
                table_id=tbl.id,
                schema_json=schema,
                column_count=len(schema),
                checksum=checksum,
            )
            db.add(snap)
            ok += 1
        except Exception as exc:
            errors.append({"table": tbl.table_name, "error": str(exc)})
    await db.commit()
    return {"total": total, "successful": ok, "failed": len(errors), "errors": errors}


@router.get("/{table_id}", response_model=list[SchemaSnapshotResponse])
async def get_snapshots(
    table_id: UUID,
    limit: int = 10,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """List schema snapshots for a table, newest first."""
    tbl, _ = await _resolve_table(db, table_id, user)
    rows = list(
        await db.scalars(
            select(SchemaSnapshot)
            .where(SchemaSnapshot.table_id == tbl.id)
            .order_by(desc(SchemaSnapshot.captured_at))
            .limit(limit)
            .offset(offset)
        )
    )
    return rows


@router.get("/{table_id}/latest", response_model=SchemaSnapshotResponse)
async def get_latest_snapshot(
    table_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Return the most recent snapshot for a table."""
    tbl, _ = await _resolve_table(db, table_id, user)
    snap = await db.scalar(
        select(SchemaSnapshot)
        .where(SchemaSnapshot.table_id == tbl.id)
        .order_by(desc(SchemaSnapshot.captured_at))
        .limit(1)
    )
    if not snap:
        raise ResourceNotFoundError("No snapshots found for this table")
    return snap


@router.get("/{table_id}/compare", response_model=SnapshotCompareResponse)
async def compare_snapshots(
    table_id: UUID,
    snapshot_id_old: UUID | None = None,
    snapshot_id_new: UUID | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Compare two snapshots; if ids omitted, compare last two captured."""
    tbl, _ = await _resolve_table(db, table_id, user)

    async def _get_snap(snap_id: UUID) -> SchemaSnapshot:
        s = await db.scalar(
            select(SchemaSnapshot).where(
                SchemaSnapshot.id == snap_id, SchemaSnapshot.table_id == tbl.id
            )
        )
        if not s:
            raise ResourceNotFoundError(f"Snapshot {snap_id} not found")
        return s

    if snapshot_id_new:
        new_snap = await _get_snap(snapshot_id_new)
        old_snap = await _get_snap(snapshot_id_old) if snapshot_id_old else None
    else:
        snaps = list(
            await db.scalars(
                select(SchemaSnapshot)
                .where(SchemaSnapshot.table_id == tbl.id)
                .order_by(desc(SchemaSnapshot.captured_at))
                .limit(2)
            )
        )
        if not snaps:
            raise ResourceNotFoundError("No snapshots available")
        new_snap = snaps[0]
        old_snap = snaps[1] if len(snaps) > 1 else None

    changes = SchemaComparator.compare_schemas(
        old_snap.schema_json if old_snap else None, new_snap.schema_json
    )
    return SnapshotCompareResponse(
        old_snapshot=(
            SchemaSnapshotResponse.model_validate(old_snap) if old_snap else None
        ),
        new_snapshot=SchemaSnapshotResponse.model_validate(new_snap),
        changes=changes,
    )
