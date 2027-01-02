"""Tests for app.db.database: session lifecycle and table initialisation."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from app.db import database


@pytest.mark.asyncio
async def test_get_db_yields_session_and_closes_it() -> None:
    session = AsyncMock()
    with patch.object(database, "SessionLocal", return_value=session):
        gen = database.get_db()
        assert await gen.__anext__() is session
        session.close.assert_not_awaited()
        with pytest.raises(StopAsyncIteration):
            await gen.__anext__()
    session.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_db_closes_session_when_request_fails() -> None:
    session = AsyncMock()
    with patch.object(database, "SessionLocal", return_value=session):
        gen = database.get_db()
        await gen.__anext__()
        with pytest.raises(RuntimeError):
            await gen.athrow(RuntimeError("boom"))
    session.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_init_db_creates_tables_and_is_idempotent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{tmp_path / 'init.db'}", poolclass=NullPool
    )
    monkeypatch.setattr(database, "engine", engine)

    await database.init_db()
    await database.init_db()  # second call must not fail

    async with engine.connect() as conn:
        tables = await conn.run_sync(lambda c: set(inspect(c).get_table_names()))
    await engine.dispose()
    assert {"users", "data_sources"} <= tables
