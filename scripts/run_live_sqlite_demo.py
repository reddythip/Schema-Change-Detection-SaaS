from __future__ import annotations

import asyncio
import os
import sqlite3
import tempfile
from pathlib import Path
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import SessionLocal
from app.db.models import Alert, DataSource, DataSourceType, SchemaChange, SchemaSnapshot, Table, User, UserRole
from app.services.auth_service import hash_password
from app.services.encryption_service import encrypt
from app.services.scheduler import check_table_schema

DEMO_EMAIL = "realtime@schemawatchdemo.com"
DEMO_PASSWORD = "DemoPass123!"
SOURCE_DB_ENV_VAR = "LIVE_DEMO_DB_PATH"
SOURCE_TABLE = "orders"


def resolve_source_db_path() -> Path:
    """Return the absolute path of the demo source DB (env override or temp dir).

    The file at this path is deleted and recreated on every run.
    """
    configured = os.environ.get(SOURCE_DB_ENV_VAR)
    if configured:
        return Path(configured).expanduser().resolve()
    return Path(tempfile.gettempdir()).resolve() / "live_demo_source.db"


SOURCE_DB_PATH = resolve_source_db_path()


def reset_source_db() -> None:
    SOURCE_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if SOURCE_DB_PATH.exists():
        SOURCE_DB_PATH.unlink()
    conn = sqlite3.connect(SOURCE_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY,
            amount REAL NOT NULL,
            status TEXT NOT NULL
        )
        """
    )
    cur.execute("INSERT INTO orders (amount, status) VALUES (125.50, 'pending')")
    cur.execute("INSERT INTO orders (amount, status) VALUES (54.10, 'paid')")
    conn.commit()
    conn.close()


def apply_live_schema_change() -> None:
    conn = sqlite3.connect(SOURCE_DB_PATH)
    cur = conn.cursor()
    cur.execute("ALTER TABLE orders ADD COLUMN currency TEXT DEFAULT 'USD'")
    conn.commit()
    conn.close()


def apply_second_schema_change() -> None:
    conn = sqlite3.connect(SOURCE_DB_PATH)
    cur = conn.cursor()
    cur.execute("ALTER TABLE orders ADD COLUMN customer_note TEXT")
    conn.commit()
    conn.close()


def apply_third_schema_change() -> None:
    # SQLite does not support DROP COLUMN broadly, so recreate the table to remove one column.
    conn = sqlite3.connect(SOURCE_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE orders_new (
            id INTEGER PRIMARY KEY,
            amount REAL NOT NULL,
            currency TEXT DEFAULT 'USD',
            customer_note TEXT
        )
        """
    )
    cur.execute(
        """
        INSERT INTO orders_new (id, amount, currency, customer_note)
        SELECT id, amount, currency, customer_note
        FROM orders
        """
    )
    cur.execute("DROP TABLE orders")
    cur.execute("ALTER TABLE orders_new RENAME TO orders")
    conn.commit()
    conn.close()


async def delete_user_graph(db: AsyncSession, user: User) -> None:
    ds_ids = list(await db.scalars(select(DataSource.id).where(DataSource.user_id == user.id)))
    table_ids: list[UUID] = []
    if ds_ids:
        table_ids = list(await db.scalars(select(Table.id).where(Table.data_source_id.in_(ds_ids))))

    if table_ids:
        change_ids = list(await db.scalars(select(SchemaChange.id).where(SchemaChange.table_id.in_(table_ids))))
        if change_ids:
            await db.execute(delete(Alert).where(Alert.schema_change_id.in_(change_ids)))
        await db.execute(delete(SchemaSnapshot).where(SchemaSnapshot.table_id.in_(table_ids)))
        await db.execute(delete(SchemaChange).where(SchemaChange.table_id.in_(table_ids)))
        await db.execute(delete(Table).where(Table.id.in_(table_ids)))

    if ds_ids:
        await db.execute(delete(DataSource).where(DataSource.id.in_(ds_ids)))

    await db.execute(delete(Alert).where(Alert.user_id == user.id))
    await db.execute(delete(User).where(User.id == user.id))
    await db.commit()


async def setup_app_records() -> tuple[User, DataSource, Table]:
    async with SessionLocal() as db:
        existing = await db.scalar(select(User).where(User.email == DEMO_EMAIL))
        if existing:
            await delete_user_graph(db, existing)

        user = User(
            email=DEMO_EMAIL,
            password_hash=hash_password(DEMO_PASSWORD),
            role=UserRole.admin,
            is_active=True,
        )
        db.add(user)
        await db.flush()

        datasource = DataSource(
            user_id=user.id,
            name="Live SQLite Source",
            type=DataSourceType.sqlite,
            connection_string=encrypt(f"sqlite:///{SOURCE_DB_PATH.as_posix()}"),
            is_active=True,
        )
        db.add(datasource)
        await db.flush()

        table = Table(
            data_source_id=datasource.id,
            table_name=SOURCE_TABLE,
            schema_name=None,
            description="Live demo source table",
            is_active=True,
            check_interval=60,
        )
        db.add(table)
        await db.commit()
        await db.refresh(user)
        await db.refresh(datasource)
        await db.refresh(table)
        return user, datasource, table


async def summarize(table_id: UUID, user_id: UUID) -> tuple[int, int, int]:
    async with SessionLocal() as db:
        snapshots = await db.execute(select(SchemaSnapshot.id).where(SchemaSnapshot.table_id == table_id))
        changes = await db.execute(select(SchemaChange.id).where(SchemaChange.table_id == table_id))
        alerts = await db.execute(select(Alert.id).where(Alert.user_id == user_id))
        return len(snapshots.all()), len(changes.all()), len(alerts.all())


def main() -> None:
    reset_source_db()
    user, datasource, table = asyncio.run(setup_app_records())

    # Baseline capture with the original schema.
    check_table_schema(str(table.id))

    # First real schema change.
    apply_live_schema_change()
    check_table_schema(str(table.id))

    # Second real schema change.
    apply_second_schema_change()
    check_table_schema(str(table.id))

    # Third real schema change (column removal via table rebuild).
    apply_third_schema_change()
    check_table_schema(str(table.id))

    snapshots, changes, alerts = asyncio.run(summarize(table.id, user.id))

    print("Live SQLite demo completed")
    print(f"Login email: {DEMO_EMAIL}")
    print(f"Login password: {DEMO_PASSWORD}")
    print(f"Source DB: {SOURCE_DB_PATH}")
    print(f"Datasource name: {datasource.name}")
    print(f"Table name: {table.table_name}")
    print(f"Snapshots stored: {snapshots}")
    print(f"Changes stored: {changes}")
    print(f"Alerts stored: {alerts}")
    print("Changes performed:")
    print("1) ALTER TABLE orders ADD COLUMN currency TEXT DEFAULT 'USD'")
    print("2) ALTER TABLE orders ADD COLUMN customer_note TEXT")
    print("3) Rebuilt orders table without status column")


if __name__ == "__main__":
    main()
