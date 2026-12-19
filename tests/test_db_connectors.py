"""Unit tests for app/services/db_connectors.py."""

from __future__ import annotations

import sqlite3
import sys
import types
from pathlib import Path
from typing import Any

import pytest

from app.core.exceptions import ResourceNotFoundError
from app.services.db_connectors import (
    PostgreSQLConnector,
    SchemaConnectorFactory,
    SnowflakeConnector,
    SQLiteConnector,
    _normalise,
)


@pytest.fixture
def sqlite_db(tmp_path: Path) -> Path:
    path = tmp_path / "demo.db"
    conn = sqlite3.connect(path)
    conn.execute(
        'CREATE TABLE users (id INTEGER PRIMARY KEY, email VARCHAR(255), "no type")'
    )
    conn.execute('CREATE TABLE "odd""name" (a TEXT)')
    conn.commit()
    conn.close()
    return path


# ── _normalise ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("VARCHAR(255)", "varchar"),
        ("character varying", "varchar"),
        ("  Integer ", "int"),
        ("int8", "bigint"),
        ("double precision", "float"),
        ("NUMERIC(10, 2)", "decimal"),
        ("timestamp with time zone", "timestamptz"),
        ("time without time zone", "time"),
        ("jsonb", "jsonb"),
    ],
)
def test_normalise(raw: str, expected: str) -> None:
    assert _normalise(raw) == expected


# ── SQLite connector ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("prefix", ["", "sqlite:///"])
async def test_sqlite_fetch_schema(sqlite_db: Path, prefix: str) -> None:
    connector = SQLiteConnector(f"{prefix}{sqlite_db}")
    await connector.connect()
    try:
        schema = await connector.fetch_schema("users")
    finally:
        await connector.disconnect()
    # Empty declared type falls back to "text"; names keep declaration order.
    assert schema == {"id": "int", "email": "varchar", "no type": "text"}
    assert list(schema) == ["id", "email", "no type"]


async def test_sqlite_fetch_schema_connects_lazily(sqlite_db: Path) -> None:
    connector = SQLiteConnector(str(sqlite_db))
    try:
        assert await connector.fetch_schema("users")
        assert connector._conn is not None
    finally:
        await connector.disconnect()


async def test_sqlite_missing_table_raises(sqlite_db: Path) -> None:
    connector = SQLiteConnector(str(sqlite_db))
    try:
        with pytest.raises(ResourceNotFoundError):
            await connector.fetch_schema("does_not_exist")
    finally:
        await connector.disconnect()


async def test_sqlite_table_name_with_quote_is_escaped(sqlite_db: Path) -> None:
    connector = SQLiteConnector(str(sqlite_db))
    try:
        assert await connector.fetch_schema('odd"name') == {"a": "text"}
        # An injection-style name is treated as a (missing) table, not as SQL.
        with pytest.raises(ResourceNotFoundError):
            await connector.fetch_schema('users"); DROP TABLE users; --')
        assert await connector.fetch_schema("users")
    finally:
        await connector.disconnect()


async def test_sqlite_test_connection(sqlite_db: Path) -> None:
    good = SQLiteConnector(str(sqlite_db))
    try:
        assert await good.test_connection() is True
    finally:
        await good.disconnect()

    bad = SQLiteConnector(str(sqlite_db.parent / "missing_dir" / "x.db"))
    assert await bad.test_connection() is False


def test_sqlite_db_path_parsing() -> None:
    # The leading slash before a drive letter is dropped ("/C:/x" -> "C:/x").
    windows = SQLiteConnector("sqlite:////C:/data/demo.db")._db_path()
    assert windows.replace("\\", "/").endswith("C:/data/demo.db")
    # Percent-encoding is decoded.
    assert SQLiteConnector("sqlite:///a%20b.db")._db_path().endswith("a b.db")


# ── Factory ──────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "db_type,cls",
    [
        ("postgres", PostgreSQLConnector),
        ("POSTGRES", PostgreSQLConnector),
        ("snowflake", SnowflakeConnector),
        ("sqlite", SQLiteConnector),
    ],
)
def test_factory_get_connector(db_type: str, cls: type) -> None:
    connector = SchemaConnectorFactory.get_connector(db_type, "dsn")
    assert isinstance(connector, cls)
    assert connector.connection_string == "dsn"


def test_factory_unsupported_type() -> None:
    with pytest.raises(ValueError, match="Unsupported database type"):
        SchemaConnectorFactory.get_connector("oracle", "dsn")


async def test_factory_fetch_schema_disconnects_on_error(sqlite_db: Path) -> None:
    assert await SchemaConnectorFactory.fetch_schema(
        "sqlite", str(sqlite_db), "users"
    ) == {"id": "int", "email": "varchar", "no type": "text"}
    with pytest.raises(ResourceNotFoundError):
        await SchemaConnectorFactory.fetch_schema("sqlite", str(sqlite_db), "nope")


async def test_factory_fetch_schema_always_disconnects(monkeypatch: Any) -> None:
    events: list[str] = []

    class Fake(SQLiteConnector):
        async def connect(self) -> None:
            events.append("connect")

        async def fetch_schema(self, table_name: str) -> dict[str, str]:
            raise RuntimeError("boom")

        async def disconnect(self) -> None:
            events.append("disconnect")

    monkeypatch.setitem(SchemaConnectorFactory._REGISTRY, "sqlite", Fake)
    with pytest.raises(RuntimeError):
        await SchemaConnectorFactory.fetch_schema("sqlite", "x", "t")
    assert events == ["connect", "disconnect"]


# ── PostgreSQL connector (fake pool) ─────────────────────────────────────────


class FakePool:
    def __init__(self, rows: list[dict[str, str]], fail: bool = False) -> None:
        self.rows = rows
        self.fail = fail
        self.calls: list[tuple[Any, ...]] = []

    async def fetch(self, query: str, *args: Any) -> list[dict[str, str]]:
        self.calls.append(args)
        return self.rows

    async def fetchval(self, query: str) -> int:
        if self.fail:
            raise ConnectionError("down")
        return 1

    async def close(self) -> None:
        self.closed = True


async def test_postgres_fetch_schema_default_and_explicit_schema() -> None:
    connector = PostgreSQLConnector("postgresql://x")
    pool = FakePool(
        [
            {"column_name": "id", "data_type": "integer"},
            {"column_name": "name", "data_type": "character varying"},
        ]
    )
    connector._conn = pool
    assert await connector.fetch_schema("users") == {"id": "int", "name": "varchar"}
    await connector.fetch_schema("sales.orders")
    assert pool.calls == [("public", "users"), ("sales", "orders")]


async def test_postgres_missing_table_raises() -> None:
    connector = PostgreSQLConnector("postgresql://x")
    connector._conn = FakePool([])
    with pytest.raises(ResourceNotFoundError):
        await connector.fetch_schema("ghost")


async def test_postgres_test_connection_and_disconnect() -> None:
    ok = PostgreSQLConnector("postgresql://x")
    ok._conn = FakePool([])
    assert await ok.test_connection() is True
    await ok.disconnect()
    assert ok._conn.closed is True

    down = PostgreSQLConnector("postgresql://x")
    down._conn = FakePool([], fail=True)
    assert await down.test_connection() is False


# ── Snowflake connector (fake driver) ────────────────────────────────────────


class FakeCursor:
    def __init__(self, rows: list[tuple[str, str]]) -> None:
        self.rows = rows
        self.queries: list[str] = []

    def execute(self, query: str) -> None:
        self.queries.append(query)

    def fetchall(self) -> list[tuple[str, str]]:
        return self.rows


class FakeSnowflakeConn:
    def __init__(self, rows: list[tuple[str, str]]) -> None:
        self.cur = FakeCursor(rows)

    def cursor(self) -> FakeCursor:
        return self.cur

    def close(self) -> None:
        self.closed = True


async def test_snowflake_fetch_schema_uppercases_and_lowercases() -> None:
    connector = SnowflakeConnector("snowflake://u:p@acct/db")
    conn = FakeSnowflakeConn([("ID", "NUMBER"), ("NAME", "VARCHAR")])
    connector._conn = conn
    schema = await connector.fetch_schema("analytics.orders")
    assert schema == {"id": "number", "name": "varchar"}
    query = conn.cur.queries[0]
    assert "TABLE_SCHEMA = 'ANALYTICS'" in query
    assert "TABLE_NAME = 'ORDERS'" in query

    await connector.fetch_schema("orders")
    assert "TABLE_SCHEMA = 'PUBLIC'" in conn.cur.queries[1]


async def test_snowflake_missing_table_raises() -> None:
    connector = SnowflakeConnector("snowflake://u:p@acct/db")
    connector._conn = FakeSnowflakeConn([])
    with pytest.raises(ResourceNotFoundError):
        await connector.fetch_schema("ghost")


async def test_snowflake_connect_parses_dsn(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}
    fake_pkg = types.ModuleType("snowflake")
    fake_mod = types.ModuleType("snowflake.connector")
    fake_mod.connect = lambda **kw: captured.update(kw) or object()  # type: ignore
    fake_pkg.connector = fake_mod  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "snowflake", fake_pkg)
    monkeypatch.setitem(sys.modules, "snowflake.connector", fake_mod)

    connector = SnowflakeConnector("snowflake://bob:pw@myacct/MYDB?warehouse=WH1")
    await connector.connect()
    assert captured == {
        "user": "bob",
        "password": "pw",
        "account": "myacct",
        "database": "MYDB",
        "warehouse": "WH1",
        "schema": "PUBLIC",
    }
