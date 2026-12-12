from __future__ import annotations

import logging
import os
from abc import ABC, abstractmethod
from typing import Any
from urllib.parse import unquote

logger = logging.getLogger(__name__)

# ── Type normalisation map ───────────────────────────────────────────────────
_TYPE_ALIASES: dict[str, str] = {
    "character varying": "varchar",
    "character": "char",
    "integer": "int",
    "int4": "int",
    "int8": "bigint",
    "int2": "smallint",
    "double precision": "float",
    "real": "float",
    "numeric": "decimal",
    "boolean": "bool",
    "timestamp without time zone": "timestamp",
    "timestamp with time zone": "timestamptz",
    "time without time zone": "time",
    "time with time zone": "timetz",
}


def _normalise(db_type: str) -> str:
    """Return the canonical type name for comparison purposes."""
    lower = db_type.lower().strip()
    # Strip length qualifiers e.g. varchar(255) → varchar
    base = lower.split("(")[0].strip()
    return _TYPE_ALIASES.get(base, base)


# ── Abstract base ────────────────────────────────────────────────────────────


class DatabaseConnector(ABC):
    """Abstract interface every connector must implement."""

    def __init__(self, connection_string: str) -> None:
        self.connection_string = connection_string
        self._conn: Any = None

    @abstractmethod
    async def connect(self) -> None: ...

    @abstractmethod
    async def disconnect(self) -> None: ...

    @abstractmethod
    async def fetch_schema(self, table_name: str) -> dict[str, str]: ...

    @abstractmethod
    async def test_connection(self) -> bool: ...


# ── PostgreSQL connector ──────────────────────────────────────────────────────


class PostgreSQLConnector(DatabaseConnector):
    """Async PostgreSQL connector using asyncpg with connection pooling."""

    async def connect(self) -> None:
        """Create an asyncpg connection pool."""
        import asyncpg  # type: ignore[import]

        self._conn = await asyncpg.create_pool(  # type: ignore[attr-defined]
            self.connection_string,
            min_size=2,
            max_size=10,
            command_timeout=30,
        )
        logger.info("PostgreSQL pool created")

    async def disconnect(self) -> None:
        """Close the connection pool."""
        if self._conn:
            await self._conn.close()
            logger.info("PostgreSQL pool closed")

    async def fetch_schema(self, table_name: str) -> dict[str, str]:
        """Return {column_name: normalised_type} for the given table."""
        if not self._conn:
            await self.connect()
        # Handle optional schema prefix
        parts = table_name.split(".", 1)
        schema, table = (
            (parts[0], parts[1]) if len(parts) == 2 else ("public", parts[0])
        )
        query = """
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = $1 AND table_name = $2
            ORDER BY ordinal_position
        """
        rows = await self._conn.fetch(query, schema, table)
        if not rows:
            from app.core.exceptions import ResourceNotFoundError

            raise ResourceNotFoundError(
                f"Table '{table_name}' not found or has no columns"
            )
        result = {row["column_name"]: _normalise(row["data_type"]) for row in rows}
        logger.info("Fetched schema for %s (%d cols)", table_name, len(result))
        return result

    async def test_connection(self) -> bool:
        """Run a trivial query to verify the connection."""
        try:
            if not self._conn:
                await self.connect()
            await self._conn.fetchval("SELECT 1")
            logger.info("PostgreSQL connection test passed")
            return True
        except Exception as exc:
            logger.error("PostgreSQL connection test failed: %s", exc)
            return False


# ── Snowflake connector ───────────────────────────────────────────────────────


class SnowflakeConnector(DatabaseConnector):
    """Synchronous Snowflake connector (wrapped for async compatibility)."""

    async def connect(self) -> None:
        """Create a Snowflake connection from a DSN-style connection string."""
        # Expected format: snowflake://user:pass@account/database?warehouse=WH&schema=PUBLIC
        from urllib.parse import parse_qs, urlparse

        import snowflake.connector as sf  # type: ignore[import]

        p = urlparse(self.connection_string)
        qs = parse_qs(p.query)
        self._conn = sf.connect(  # type: ignore[no-untyped-call]
            user=p.username,
            password=p.password,
            account=p.hostname,
            database=(p.path.lstrip("/") or None),
            warehouse=qs.get("warehouse", [None])[0],
            schema=qs.get("schema", ["PUBLIC"])[0],
        )
        logger.info("Snowflake connection opened")

    async def disconnect(self) -> None:
        """Close the Snowflake connection."""
        if self._conn:
            self._conn.close()
            logger.info("Snowflake connection closed")

    async def fetch_schema(self, table_name: str) -> dict[str, str]:
        """Return {column_name: normalised_type} for the given Snowflake table."""
        if not self._conn:
            await self.connect()
        parts = table_name.upper().split(".", 1)
        schema, table = (
            (parts[0], parts[1]) if len(parts) == 2 else ("PUBLIC", parts[0])
        )
        query = f"""
            SELECT COLUMN_NAME, DATA_TYPE
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = '{schema}' AND TABLE_NAME = '{table}'
            ORDER BY ORDINAL_POSITION
        """  # nosec — values are upper-cased and not user-provided directly
        cursor = self._conn.cursor()
        cursor.execute(query)
        rows = cursor.fetchall()
        if not rows:
            from app.core.exceptions import ResourceNotFoundError

            raise ResourceNotFoundError(f"Table '{table_name}' not found in Snowflake")
        result = {row[0].lower(): _normalise(row[1]) for row in rows}
        logger.info(
            "Fetched Snowflake schema for %s (%d cols)", table_name, len(result)
        )
        return result

    async def test_connection(self) -> bool:
        """Run SELECT 1 to verify connectivity."""
        try:
            if not self._conn:
                await self.connect()
            cursor = self._conn.cursor()
            cursor.execute("SELECT 1")
            logger.info("Snowflake connection test passed")
            return True
        except Exception as exc:
            logger.error("Snowflake connection test failed: %s", exc)
            return False


class SQLiteConnector(DatabaseConnector):
    """Async SQLite connector for local live demos and tests."""

    def _db_path(self) -> str:
        path = self.connection_string
        if path.startswith("sqlite:///"):
            path = path.removeprefix("sqlite:///")
        path = unquote(path)
        if len(path) >= 3 and path[0] == "/" and path[2] == ":":
            path = path[1:]
        return os.path.abspath(path)

    async def connect(self) -> None:
        import aiosqlite  # type: ignore[import]

        self._conn = await aiosqlite.connect(self._db_path())
        self._conn.row_factory = aiosqlite.Row
        logger.info("SQLite connection opened")

    async def disconnect(self) -> None:
        if self._conn:
            await self._conn.close()
            logger.info("SQLite connection closed")

    async def fetch_schema(self, table_name: str) -> dict[str, str]:
        if not self._conn:
            await self.connect()
        safe_name = table_name.replace('"', '""')
        cursor = await self._conn.execute(f'PRAGMA table_info("{safe_name}")')
        rows = await cursor.fetchall()
        await cursor.close()
        if not rows:
            from app.core.exceptions import ResourceNotFoundError

            raise ResourceNotFoundError(
                f"Table '{table_name}' not found or has no columns"
            )
        result = {row["name"]: _normalise(row["type"] or "text") for row in rows}
        logger.info("Fetched SQLite schema for %s (%d cols)", table_name, len(result))
        return result

    async def test_connection(self) -> bool:
        try:
            if not self._conn:
                await self.connect()
            cursor = await self._conn.execute("SELECT 1")
            await cursor.fetchone()
            await cursor.close()
            logger.info("SQLite connection test passed")
            return True
        except Exception as exc:
            logger.error("SQLite connection test failed: %s", exc)
            return False


# ── Factory ───────────────────────────────────────────────────────────────────


class SchemaConnectorFactory:
    """Create connector instances and provide a one-shot schema fetch."""

    _REGISTRY: dict[str, type[DatabaseConnector]] = {
        "postgres": PostgreSQLConnector,
        "snowflake": SnowflakeConnector,
        "sqlite": SQLiteConnector,
    }

    @classmethod
    def get_connector(cls, db_type: str, connection_string: str) -> DatabaseConnector:
        """Instantiate and return the connector for the given db_type."""
        cls_type = cls._REGISTRY.get(db_type.lower())
        if cls_type is None:
            raise ValueError(f"Unsupported database type: {db_type!r}")
        return cls_type(connection_string)

    @classmethod
    async def fetch_schema(
        cls, db_type: str, connection_string: str, table_name: str
    ) -> dict[str, str]:
        """Connect, fetch schema, disconnect, and return the result."""
        connector = cls.get_connector(db_type, connection_string)
        try:
            await connector.connect()
            return await connector.fetch_schema(table_name)
        finally:
            await connector.disconnect()
