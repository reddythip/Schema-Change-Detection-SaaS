"""Shared fixtures for API route tests."""

from __future__ import annotations

import asyncio
import sqlite3
from collections.abc import AsyncGenerator, Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.db import database
from app.db.database import Base, get_db
from app.main import app


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """TestClient wired to a per-test SQLite file instead of the configured DB."""
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{tmp_path / 'app.db'}", poolclass=NullPool
    )

    async def _create_tables() -> None:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(_create_tables())
    sessions = async_sessionmaker(engine, autoflush=False, expire_on_commit=False)

    async def _get_db() -> AsyncGenerator[AsyncSession, None]:
        async with sessions() as session:
            yield session

    app.dependency_overrides[get_db] = _get_db
    # The manual schema check opens its own session rather than using get_db.
    monkeypatch.setattr(database, "SessionLocal", sessions)
    # Not used as a context manager, so the app lifespan (real DB init) never runs.
    yield TestClient(app)
    app.dependency_overrides.pop(get_db, None)
    asyncio.run(engine.dispose())


@pytest.fixture
def source_db(tmp_path: Path) -> Path:
    """A SQLite database that plays the role of the monitored data source."""
    path = tmp_path / "source.db"
    conn = sqlite3.connect(path)
    try:
        conn.execute("CREATE TABLE orders (id INTEGER, amount REAL, note TEXT)")
        conn.commit()
    finally:
        conn.close()
    return path
