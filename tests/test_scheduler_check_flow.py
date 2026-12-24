"""Tests for the snapshot -> diff -> alert flow in run_table_schema_check."""

from __future__ import annotations

import hashlib
import json
import uuid
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.db.models import SchemaChange, SchemaSnapshot
from app.services import scheduler
from app.services.scheduler import run_table_schema_check


@pytest.fixture(autouse=True)
def _clean_counters() -> Any:
    scheduler._failure_counters.clear()
    yield
    scheduler._failure_counters.clear()


def _setup(
    monkeypatch: pytest.MonkeyPatch,
    prev_schema: dict[str, Any] | None,
    new_schema: dict[str, Any],
) -> SimpleNamespace:
    """Patch the collaborators of run_table_schema_check; db.add records objects."""
    from app.db import database
    from app.services import alert_service, db_connectors, encryption_service

    ds = SimpleNamespace(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        name="warehouse",
        type=SimpleNamespace(value="sqlite"),
        connection_string="sqlite:///x.db",
    )
    table = SimpleNamespace(
        id=uuid.uuid4(), data_source_id=ds.id, table_name="orders", last_checked_at=None
    )
    prev = SimpleNamespace(schema_json=prev_schema) if prev_schema is not None else None

    added: list[Any] = []
    db = MagicMock()
    db.scalar = AsyncMock(side_effect=[table, ds, prev])
    db.add = MagicMock(side_effect=added.append)
    db.flush = AsyncMock()
    db.commit = AsyncMock()

    session = MagicMock()
    session.__aenter__ = AsyncMock(return_value=db)
    session.__aexit__ = AsyncMock(return_value=False)
    monkeypatch.setattr(database, "SessionLocal", MagicMock(return_value=session))
    monkeypatch.setattr(
        db_connectors.SchemaConnectorFactory,
        "fetch_schema",
        AsyncMock(return_value=new_schema),
    )
    monkeypatch.setattr(encryption_service, "decrypt", lambda value: value)
    create_alert = AsyncMock()
    monkeypatch.setattr(alert_service.AlertService, "create_alert", create_alert)
    return SimpleNamespace(
        db=db, table=table, ds=ds, added=added, create_alert=create_alert
    )


@pytest.mark.asyncio
async def test_first_check_stores_snapshot_without_changes_or_alerts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    schema = {"id": "integer", "email": "varchar(255)"}
    ctx = _setup(monkeypatch, None, schema)

    assert await run_table_schema_check(str(ctx.table.id)) == 0

    assert len(ctx.added) == 1
    snap = ctx.added[0]
    assert isinstance(snap, SchemaSnapshot)
    assert snap.table_id == ctx.table.id
    assert snap.schema_json == schema
    assert snap.column_count == 2
    assert (
        snap.checksum
        == hashlib.md5(json.dumps(schema, sort_keys=True).encode()).hexdigest()
    )
    ctx.create_alert.assert_not_called()
    ctx.db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_unchanged_schema_stores_snapshot_but_no_changes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    schema = {"id": "integer"}
    ctx = _setup(monkeypatch, dict(schema), schema)

    assert await run_table_schema_check(str(ctx.table.id)) == 0

    assert [type(o) for o in ctx.added] == [SchemaSnapshot]
    ctx.create_alert.assert_not_called()
    assert ctx.table.last_checked_at is not None


@pytest.mark.asyncio
async def test_detected_changes_are_persisted_and_alerted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prev = {"id": "integer", "legacy": "text", "age": "varchar(10)"}
    new = {"id": "integer", "age": "int", "email": "varchar(255)"}
    ctx = _setup(monkeypatch, prev, new)

    assert await run_table_schema_check(str(ctx.table.id)) == 3

    changes = [o for o in ctx.added if isinstance(o, SchemaChange)]
    by_col = {c.column_name: c for c in changes}
    assert set(by_col) == {"email", "age", "legacy"}
    assert by_col["email"].change_type == "added"
    assert by_col["email"].impact_level == "low"
    assert by_col["age"].change_type == "type_changed"
    assert (by_col["age"].old_value, by_col["age"].new_value) == ("varchar", "int")
    assert by_col["age"].impact_level == "critical"
    assert by_col["legacy"].change_type == "removed"
    assert by_col["legacy"].impact_level == "critical"
    assert all(c.table_id == ctx.table.id for c in changes)

    # one snapshot of the *new* schema, and one alert per change
    snaps = [o for o in ctx.added if isinstance(o, SchemaSnapshot)]
    assert len(snaps) == 1 and snaps[0].schema_json == new
    assert ctx.create_alert.await_count == 3
    for call in ctx.create_alert.await_args_list:
        assert call.args[1] == ctx.ds.user_id
        assert call.args[2] == "Schema change: orders"
        assert call.args[5] == "schema_change"
    ctx.db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_missing_table_is_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    ctx = _setup(monkeypatch, None, {})
    ctx.db.scalar = AsyncMock(return_value=None)

    assert await run_table_schema_check(str(uuid.uuid4())) == 0

    ctx.db.commit.assert_not_called()
    ctx.create_alert.assert_not_called()
