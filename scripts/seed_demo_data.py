from __future__ import annotations

import asyncio
import hashlib
import json
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import delete, select

from app.db.database import SessionLocal
from app.db.models import (
    Alert,
    AlertType,
    ChangeType,
    ConnectionStatus,
    DataSource,
    DataSourceType,
    ImpactLevel,
    SchemaChange,
    SchemaSnapshot,
    Severity,
    Table,
    User,
    UserRole,
)
from app.services.auth_service import hash_password
from app.services.encryption_service import encrypt

DEMO_EMAIL = "demo@schemawatchdemo.com"
DEMO_PASSWORD = "DemoPass123!"


def _checksum(schema_obj: dict[str, object]) -> str:
    return hashlib.md5(json.dumps(schema_obj, sort_keys=True).encode()).hexdigest()  # nosec


async def seed() -> None:
    now = datetime.now(timezone.utc)

    async with SessionLocal() as db:
        # Remove previous demo data so reruns are idempotent.
        existing_user = await db.scalar(select(User).where(User.email == DEMO_EMAIL))
        if existing_user:
            ds_ids = [
                row[0]
                for row in (
                    await db.execute(select(DataSource.id).where(DataSource.user_id == existing_user.id))
                ).all()
            ]
            table_ids: list[UUID] = []
            if ds_ids:
                table_ids = [
                    row[0]
                    for row in (
                        await db.execute(select(Table.id).where(Table.data_source_id.in_(ds_ids)))
                    ).all()
                ]

            if table_ids:
                change_ids = [
                    row[0]
                    for row in (
                        await db.execute(select(SchemaChange.id).where(SchemaChange.table_id.in_(table_ids)))
                    ).all()
                ]
                if change_ids:
                    await db.execute(delete(Alert).where(Alert.schema_change_id.in_(change_ids)))
                await db.execute(delete(SchemaSnapshot).where(SchemaSnapshot.table_id.in_(table_ids)))
                await db.execute(delete(SchemaChange).where(SchemaChange.table_id.in_(table_ids)))
                await db.execute(delete(Table).where(Table.id.in_(table_ids)))

            if ds_ids:
                await db.execute(delete(DataSource).where(DataSource.id.in_(ds_ids)))

            await db.execute(delete(Alert).where(Alert.user_id == existing_user.id))
            await db.execute(delete(User).where(User.id == existing_user.id))
            await db.commit()

        user = User(
            email=DEMO_EMAIL,
            password_hash=hash_password(DEMO_PASSWORD),
            role=UserRole.admin,
            is_active=True,
        )
        db.add(user)
        await db.flush()

        ds_pg = DataSource(
            user_id=user.id,
            name="Billing Postgres",
            type=DataSourceType.postgres,
            connection_string=encrypt("postgresql://demo:demo@localhost:5432/billing"),
            connection_status=ConnectionStatus.connected,
            last_connected_at=now - timedelta(minutes=5),
            is_active=True,
        )
        ds_sf = DataSource(
            user_id=user.id,
            name="Warehouse Snowflake",
            type=DataSourceType.snowflake,
            connection_string=encrypt("snowflake://demo-account/demo/warehouse"),
            connection_status=ConnectionStatus.testing,
            is_active=True,
        )
        db.add_all([ds_pg, ds_sf])
        await db.flush()

        table_orders = Table(
            data_source_id=ds_pg.id,
            table_name="orders",
            schema_name="public",
            description="Core billing orders",
            last_checked_at=now - timedelta(minutes=8),
            check_interval=3600,
            is_active=True,
        )
        table_customers = Table(
            data_source_id=ds_pg.id,
            table_name="customers",
            schema_name="public",
            description="Customer master",
            last_checked_at=now - timedelta(minutes=12),
            check_interval=3600,
            is_active=True,
        )
        db.add_all([table_orders, table_customers])
        await db.flush()

        old_orders_schema = {
            "id": "uuid",
            "customer_id": "uuid",
            "amount": "numeric(10,2)",
            "status": "varchar(20)",
        }
        new_orders_schema = {
            "id": "uuid",
            "customer_id": "uuid",
            "amount": "numeric(12,2)",
            "status": "varchar(20)",
            "currency": "varchar(3)",
        }

        snap_old = SchemaSnapshot(
            table_id=table_orders.id,
            schema_json=old_orders_schema,
            column_count=len(old_orders_schema),
            checksum=_checksum(old_orders_schema),
            captured_at=now - timedelta(hours=2),
        )
        snap_new = SchemaSnapshot(
            table_id=table_orders.id,
            schema_json=new_orders_schema,
            column_count=len(new_orders_schema),
            checksum=_checksum(new_orders_schema),
            captured_at=now - timedelta(minutes=10),
        )
        db.add_all([snap_old, snap_new])
        await db.flush()

        ch1 = SchemaChange(
            table_id=table_orders.id,
            change_type=ChangeType.type_changed,
            column_name="amount",
            old_value="numeric(10,2)",
            new_value="numeric(12,2)",
            impact_level=ImpactLevel.medium,
            detected_at=now - timedelta(minutes=10),
        )
        ch2 = SchemaChange(
            table_id=table_orders.id,
            change_type=ChangeType.added,
            column_name="currency",
            old_value=None,
            new_value="varchar(3)",
            impact_level=ImpactLevel.low,
            detected_at=now - timedelta(minutes=9),
        )
        db.add_all([ch1, ch2])
        await db.flush()

        a1 = Alert(
            user_id=user.id,
            schema_change_id=ch1.id,
            alert_type=AlertType.schema_change,
            title="Schema change detected: orders.amount",
            message="Column type changed from numeric(10,2) to numeric(12,2)",
            severity=Severity.warning,
            is_read=False,
            sent_at=now - timedelta(minutes=10),
        )
        a2 = Alert(
            user_id=user.id,
            schema_change_id=ch2.id,
            alert_type=AlertType.schema_change,
            title="Schema change detected: orders.currency",
            message="New column added: currency (varchar(3))",
            severity=Severity.info,
            is_read=False,
            sent_at=now - timedelta(minutes=9),
        )
        db.add_all([a1, a2])

        await db.commit()

    print("Demo data seeded successfully")
    print(f"Login email: {DEMO_EMAIL}")
    print(f"Login password: {DEMO_PASSWORD}")
    print("Seeded entities: 1 user, 2 data sources, 2 tables, 2 snapshots, 2 changes, 2 alerts")


if __name__ == "__main__":
    asyncio.run(seed())
