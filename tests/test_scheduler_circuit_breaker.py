"""Tests for the scheduler's per-datasource circuit breaker."""

from __future__ import annotations

import uuid
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.services import scheduler
from app.services.scheduler import run_table_schema_check


@pytest.fixture(autouse=True)
def _clean_counters() -> Any:
    scheduler._failure_counters.clear()
    yield
    scheduler._failure_counters.clear()


class TestCircuitHelpers:
    def test_closed_by_default(self) -> None:
        assert scheduler._is_circuit_open("ds-1") is False

    def test_stays_closed_below_threshold(self) -> None:
        for _ in range(scheduler._CIRCUIT_OPEN_THRESHOLD - 1):
            scheduler._record_failure("ds-1")
        assert scheduler._is_circuit_open("ds-1") is False

    def test_opens_at_threshold(self) -> None:
        for _ in range(scheduler._CIRCUIT_OPEN_THRESHOLD):
            scheduler._record_failure("ds-1")
        assert scheduler._is_circuit_open("ds-1") is True

    def test_counters_are_per_source(self) -> None:
        for _ in range(scheduler._CIRCUIT_OPEN_THRESHOLD):
            scheduler._record_failure("ds-1")
        assert scheduler._is_circuit_open("ds-2") is False

    def test_reset_closes_circuit(self) -> None:
        for _ in range(scheduler._CIRCUIT_OPEN_THRESHOLD):
            scheduler._record_failure("ds-1")
        scheduler._reset_circuit("ds-1")
        assert scheduler._is_circuit_open("ds-1") is False
        assert "ds-1" not in scheduler._failure_counters

    def test_reset_unknown_source_is_noop(self) -> None:
        scheduler._reset_circuit("never-seen")


def _patch_check_deps(
    monkeypatch: pytest.MonkeyPatch, table: Any, ds: Any
) -> SimpleNamespace:
    """Patch DB session, connector, decrypt and alerting used by run_table_schema_check."""
    from app.db import database
    from app.services import alert_service, db_connectors, encryption_service

    db = MagicMock()
    db.scalar = AsyncMock(side_effect=[table, ds, None])
    db.flush = AsyncMock()
    db.commit = AsyncMock()

    session = MagicMock()
    session.__aenter__ = AsyncMock(return_value=db)
    session.__aexit__ = AsyncMock(return_value=False)
    monkeypatch.setattr(database, "SessionLocal", MagicMock(return_value=session))

    fetch = AsyncMock()
    monkeypatch.setattr(db_connectors.SchemaConnectorFactory, "fetch_schema", fetch)
    monkeypatch.setattr(encryption_service, "decrypt", lambda value: value)
    create_alert = AsyncMock()
    monkeypatch.setattr(alert_service.AlertService, "create_alert", create_alert)
    return SimpleNamespace(db=db, fetch=fetch, create_alert=create_alert)


def _make_table_and_ds() -> tuple[Any, Any]:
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
    return table, ds


@pytest.mark.asyncio
async def test_open_circuit_skips_fetch(monkeypatch: pytest.MonkeyPatch) -> None:
    table, ds = _make_table_and_ds()
    mocks = _patch_check_deps(monkeypatch, table, ds)
    for _ in range(scheduler._CIRCUIT_OPEN_THRESHOLD):
        scheduler._record_failure(str(ds.id))

    assert await run_table_schema_check(str(table.id)) == 0
    mocks.fetch.assert_not_called()
    mocks.db.commit.assert_not_called()


@pytest.mark.asyncio
async def test_fetch_failure_records_failure_alerts_and_reraises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    table, ds = _make_table_and_ds()
    mocks = _patch_check_deps(monkeypatch, table, ds)
    mocks.fetch.side_effect = RuntimeError("connection refused")

    with pytest.raises(RuntimeError, match="connection refused"):
        await run_table_schema_check(str(table.id))

    assert scheduler._failure_counters[str(ds.id)] == 1
    mocks.create_alert.assert_awaited_once()
    assert mocks.create_alert.await_args.args[-1] == "connection_error"


@pytest.mark.asyncio
async def test_success_resets_failure_counter(monkeypatch: pytest.MonkeyPatch) -> None:
    table, ds = _make_table_and_ds()
    mocks = _patch_check_deps(monkeypatch, table, ds)
    mocks.fetch.return_value = {"id": {"type": "int", "nullable": False}}
    for _ in range(scheduler._CIRCUIT_OPEN_THRESHOLD - 1):
        scheduler._record_failure(str(ds.id))

    assert await run_table_schema_check(str(table.id)) == 0

    assert str(ds.id) not in scheduler._failure_counters
    mocks.db.commit.assert_awaited_once()
    assert table.last_checked_at is not None
