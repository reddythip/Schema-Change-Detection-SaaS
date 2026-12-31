"""Tests for the Celery task wrappers in app.services.scheduler."""

from __future__ import annotations

import uuid
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.db import database
from app.services import scheduler


def _fake_session_local(tables: list[Any]) -> tuple[MagicMock, MagicMock]:
    """Build a SessionLocal stand-in whose session returns ``tables``."""
    db = MagicMock()
    db.scalars = AsyncMock(return_value=tables)
    ctx = MagicMock()
    ctx.__aenter__ = AsyncMock(return_value=db)
    ctx.__aexit__ = AsyncMock(return_value=False)
    return MagicMock(return_value=ctx), db


class TestCheckAllSchemas:
    def test_dispatches_one_task_per_active_table(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        tables = [SimpleNamespace(id=uuid.uuid4()) for _ in range(3)]
        session_local, _ = _fake_session_local(tables)
        monkeypatch.setattr(database, "SessionLocal", session_local)
        delay = MagicMock()
        monkeypatch.setattr(scheduler.check_table_schema, "delay", delay)

        result = scheduler.check_all_schemas.run()

        assert result == {"dispatched": 3}
        assert [c.args[0] for c in delay.call_args_list] == [str(t.id) for t in tables]

    def test_no_active_tables_dispatches_nothing(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        session_local, _ = _fake_session_local([])
        monkeypatch.setattr(database, "SessionLocal", session_local)
        delay = MagicMock()
        monkeypatch.setattr(scheduler.check_table_schema, "delay", delay)

        assert scheduler.check_all_schemas.run() == {"dispatched": 0}
        delay.assert_not_called()

    def test_query_filters_active_and_not_deleted(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        session_local, db = _fake_session_local([])
        monkeypatch.setattr(database, "SessionLocal", session_local)
        monkeypatch.setattr(scheduler.check_table_schema, "delay", MagicMock())

        scheduler.check_all_schemas.run()

        statement = str(db.scalars.call_args.args[0])
        assert "is_active" in statement
        assert "deleted_at IS NULL" in statement


class TestCheckTableSchema:
    def test_runs_schema_check_for_table_id(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        run_check = AsyncMock(return_value=2)
        monkeypatch.setattr(scheduler, "run_table_schema_check", run_check)
        table_id = str(uuid.uuid4())

        scheduler.check_table_schema.run(table_id)

        run_check.assert_awaited_once_with(table_id)

    def test_propagates_errors_so_celery_can_retry(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        run_check = AsyncMock(side_effect=RuntimeError("source down"))
        monkeypatch.setattr(scheduler, "run_table_schema_check", run_check)

        with pytest.raises(RuntimeError, match="source down"):
            scheduler.check_table_schema.run(str(uuid.uuid4()))

    def test_tasks_are_registered_with_retry_policy(self) -> None:
        for task in (scheduler.check_all_schemas, scheduler.check_table_schema):
            assert task.max_retries == 3
            assert Exception in task.autoretry_for
