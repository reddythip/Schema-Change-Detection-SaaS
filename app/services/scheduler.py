from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, cast
from uuid import UUID

from celery import Celery  # type: ignore[import-untyped]

from app.core.settings import get_settings

logger = logging.getLogger(__name__)
_s = get_settings()

# -- Celery application -------------------------------------------------------

celery_app = cast(
    Any,
    Celery(
        "schema_detection",
        broker=_s.celery_broker_url,
        backend=_s.celery_result_backend,
    ),
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_time_limit=300,
    task_soft_time_limit=280,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

# -- Beat schedule ------------------------------------------------------------

if _s.scheduler_enabled:
    celery_app.conf.beat_schedule = {
        "check-all-schemas": {
            "task": "app.services.scheduler.check_all_schemas",
            "schedule": _s.scheduler_interval,
        },
    }


# -- Circuit-breaker state ----------------------------------------------------

_failure_counters: dict[str, int] = {}
_CIRCUIT_OPEN_THRESHOLD = 5


def _is_circuit_open(source_id: str) -> bool:
    return _failure_counters.get(source_id, 0) >= _CIRCUIT_OPEN_THRESHOLD


def _record_failure(source_id: str) -> None:
    _failure_counters[source_id] = _failure_counters.get(source_id, 0) + 1


def _reset_circuit(source_id: str) -> None:
    _failure_counters.pop(source_id, None)


async def run_table_schema_check(table_id: str) -> int:
    """Run a schema check for one table and return detected change count."""
    import hashlib
    import json

    from sqlalchemy import desc, select

    from app.db.database import SessionLocal
    from app.db.models import DataSource, SchemaChange, SchemaSnapshot, Table
    from app.services.alert_service import AlertService
    from app.services.db_connectors import SchemaConnectorFactory
    from app.services.encryption_service import decrypt
    from app.services.schema_comparator import SchemaComparator

    table_uuid = UUID(table_id)

    async with SessionLocal() as db:
        table: Table | None = await db.scalar(
            select(Table).where(Table.id == table_uuid)
        )
        if not table:
            logger.warning("Table %s not found - skipping", table_id)
            return 0

        ds: DataSource | None = await db.scalar(
            select(DataSource).where(DataSource.id == table.data_source_id)
        )
        if not ds or _is_circuit_open(str(ds.id)):
            logger.warning(
                "Circuit open or datasource missing for %s - skipping", table_id
            )
            return 0

        try:
            conn_str = decrypt(ds.connection_string)
            schema = await SchemaConnectorFactory.fetch_schema(
                ds.type.value, conn_str, table.table_name
            )
            _reset_circuit(str(ds.id))
        except Exception as exc:
            _record_failure(str(ds.id))
            logger.error("Fetch schema failed for table %s: %s", table_id, exc)
            await AlertService.create_alert(
                db,
                ds.user_id,
                f"Connection error: {ds.name}",
                str(exc),
                "error",
                "connection_error",
            )
            raise

        prev: SchemaSnapshot | None = await db.scalar(
            select(SchemaSnapshot)
            .where(SchemaSnapshot.table_id == table.id)
            .order_by(desc(SchemaSnapshot.captured_at))
            .limit(1)
        )

        changes = []
        if prev:
            changes = SchemaComparator.compare_schemas(prev.schema_json, schema)

        checksum = hashlib.md5(
            json.dumps(schema, sort_keys=True).encode()
        ).hexdigest()  # nosec
        snap = SchemaSnapshot(
            table_id=table.id,
            schema_json=schema,
            column_count=len(schema),
            checksum=checksum,
        )
        db.add(snap)

        for ch in changes:
            sc = SchemaChange(
                table_id=table.id,
                change_type=ch["change_type"],
                column_name=ch["column_name"],
                old_value=ch.get("old_value"),
                new_value=ch.get("new_value"),
                impact_level=ch.get("impact_level", "low"),
            )
            db.add(sc)
            await db.flush()
            msg = SchemaComparator.format_message(table.table_name, [ch])
            await AlertService.create_alert(
                db,
                ds.user_id,
                f"Schema change: {table.table_name}",
                msg,
                "info",
                "schema_change",
                sc.id,
            )

        table.last_checked_at = datetime.now(timezone.utc)
        await db.commit()
        logger.info("check_table_schema: %s - %d change(s)", table_id, len(changes))
        return len(changes)


# -- Tasks --------------------------------------------------------------------


@celery_app.task(  # type: ignore[misc]
    bind=True,
    name="app.services.scheduler.check_all_schemas",
    autoretry_for=(Exception,),
    max_retries=3,
    retry_backoff=True,
    retry_backoff_max=30,
    retry_jitter=True,
)
def check_all_schemas(self: Any) -> dict[str, int]:
    """Dispatch per-table schema checks for every active table."""
    import asyncio

    from sqlalchemy import select

    async def _run() -> int:
        from app.db.database import SessionLocal
        from app.db.models import Table

        async with SessionLocal() as db:
            tables = list(
                await db.scalars(
                    select(Table).where(
                        Table.is_active.is_(True), Table.deleted_at.is_(None)
                    )
                )
            )

        logger.info("Dispatching schema checks for %d tables", len(tables))
        for tbl in tables:
            check_table_schema.delay(str(tbl.id))  # type: ignore[union-attr]
        return len(tables)

    total = asyncio.run(_run())
    logger.info("check_all_schemas: dispatched %d tasks", total)
    return {"dispatched": total}


@celery_app.task(  # type: ignore[misc]
    bind=True,
    name="app.services.scheduler.check_table_schema",
    autoretry_for=(Exception,),
    max_retries=3,
    retry_backoff=True,
    retry_backoff_max=30,
    retry_jitter=True,
)
def check_table_schema(self: Any, table_id: str) -> None:
    """Fetch current schema, compare to last snapshot, persist changes and alerts."""
    import asyncio

    asyncio.run(run_table_schema_check(table_id))
