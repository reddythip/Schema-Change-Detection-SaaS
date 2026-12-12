from __future__ import annotations

import logging
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.settings import get_settings

logger = logging.getLogger(__name__)
_settings = get_settings()


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""


_is_sqlite = _settings.database_url.startswith("sqlite+")

if _is_sqlite:
    engine: AsyncEngine = create_async_engine(
        _settings.database_url,
        echo=_settings.database_echo,
        pool_pre_ping=_settings.database_pool_pre_ping,
    )
else:
    engine = create_async_engine(
        _settings.database_url,
        echo=_settings.database_echo,
        pool_size=_settings.database_pool_size,
        max_overflow=_settings.database_max_overflow,
        pool_recycle=_settings.database_pool_recycle,
        pool_pre_ping=_settings.database_pool_pre_ping,
        connect_args={"server_settings": {"application_name": "schema-detection-api"}},
    )

SessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency — yields an AsyncSession and always closes it."""
    session = SessionLocal()
    try:
        yield session
    finally:
        await session.close()


async def init_db() -> None:
    """Create all database tables (idempotent)."""
    import app.db.models  # noqa: F401  # type: ignore[reportUnusedImport]

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables initialised")
