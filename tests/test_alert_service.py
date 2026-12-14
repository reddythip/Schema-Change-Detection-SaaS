"""Unit tests for AlertService against an in-memory SQLite database."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.exceptions import ResourceNotFoundError
from app.db.database import Base
from app.db.models import Alert, AlertType, Severity
from app.services.alert_service import AlertService

BASE_TIME = datetime(2026, 1, 1, tzinfo=timezone.utc)


@pytest_asyncio.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite://")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session
    await engine.dispose()


async def _seed(
    db: AsyncSession,
    user_id: UUID,
    title: str,
    minutes: int = 0,
    is_read: bool = False,
    read_at: datetime | None = None,
) -> Alert:
    """Insert an alert with an explicit sent_at so ordering is deterministic."""
    alert = Alert(
        user_id=user_id,
        title=title,
        message="msg",
        alert_type=AlertType.schema_change,
        is_read=is_read,
        read_at=read_at,
        sent_at=BASE_TIME + timedelta(minutes=minutes),
    )
    db.add(alert)
    await db.commit()
    return alert


@pytest.mark.asyncio
async def test_create_alert_persists_with_defaults(db):
    user_id = uuid4()

    alert = await AlertService.create_alert(db, user_id, "Title", "Body")

    stored = await db.get(Alert, alert.id, populate_existing=True)
    assert stored is not None
    assert (stored.user_id, stored.title, stored.message) == (user_id, "Title", "Body")
    assert stored.severity is Severity.info
    assert stored.alert_type is AlertType.schema_change
    assert stored.schema_change_id is None
    assert stored.is_read is False
    assert stored.sent_at is not None


@pytest.mark.asyncio
async def test_create_alert_converts_strings_to_enums(db):
    change_id = uuid4()

    alert = await AlertService.create_alert(
        db, uuid4(), "T", "M", "error", "connection_error", change_id
    )

    assert alert.severity is Severity.error
    assert alert.alert_type is AlertType.connection_error
    assert alert.schema_change_id == change_id


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kwargs", [{"severity": "urgent"}, {"alert_type": "carrier_pigeon"}]
)
async def test_create_alert_rejects_unknown_enum_values(db, kwargs):
    user_id = uuid4()

    with pytest.raises(ValueError):
        await AlertService.create_alert(db, user_id, "T", "M", **kwargs)

    assert await AlertService.get_user_alerts(db, user_id) == ([], 0)


@pytest.mark.asyncio
async def test_get_user_alerts_returns_only_own_newest_first(db):
    user_id = uuid4()
    await _seed(db, user_id, "old", minutes=1)
    await _seed(db, user_id, "new", minutes=3)
    await _seed(db, user_id, "mid", minutes=2)
    await _seed(db, uuid4(), "someone else's", minutes=4)

    items, total = await AlertService.get_user_alerts(db, user_id)

    assert [a.title for a in items] == ["new", "mid", "old"]
    assert total == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("is_read, expected", [(True, ["read"]), (False, ["unread"])])
async def test_get_user_alerts_filters_by_read_state(db, is_read, expected):
    user_id = uuid4()
    await _seed(db, user_id, "read", is_read=True)
    await _seed(db, user_id, "unread")

    items, total = await AlertService.get_user_alerts(db, user_id, is_read=is_read)

    assert [a.title for a in items] == expected
    assert total == 1


@pytest.mark.asyncio
async def test_get_user_alerts_paginates_but_total_counts_everything(db):
    user_id = uuid4()
    for i in range(5):
        await _seed(db, user_id, f"a{i}", minutes=i)

    items, total = await AlertService.get_user_alerts(db, user_id, limit=2, offset=2)

    assert [a.title for a in items] == ["a2", "a1"]
    assert total == 5


@pytest.mark.asyncio
async def test_mark_as_read_sets_flag_and_timestamp(db):
    user_id = uuid4()
    alert = await _seed(db, user_id, "a")

    updated = await AlertService.mark_as_read(db, alert.id, user_id)

    assert updated.is_read is True
    assert updated.read_at is not None
    assert await AlertService.get_unread_count(db, user_id) == 0


@pytest.mark.asyncio
async def test_mark_as_read_refuses_another_users_alert(db):
    owner = uuid4()
    alert = await _seed(db, owner, "private")

    with pytest.raises(ResourceNotFoundError):
        await AlertService.mark_as_read(db, alert.id, uuid4())

    assert await AlertService.get_unread_count(db, owner) == 1


@pytest.mark.asyncio
async def test_mark_as_read_unknown_id_raises(db):
    with pytest.raises(ResourceNotFoundError):
        await AlertService.mark_as_read(db, uuid4(), uuid4())


@pytest.mark.asyncio
async def test_mark_all_as_read_only_touches_own_unread_alerts(db):
    user_id, other = uuid4(), uuid4()
    await _seed(db, user_id, "u1")
    await _seed(db, user_id, "u2")
    already = await _seed(db, user_id, "done", is_read=True, read_at=BASE_TIME)
    await _seed(db, other, "theirs")

    assert await AlertService.mark_all_as_read(db, user_id) == 2

    assert await AlertService.get_unread_count(db, user_id) == 0
    assert await AlertService.get_unread_count(db, other) == 1
    await db.refresh(already)
    assert already.read_at is not None
    assert already.read_at.replace(tzinfo=timezone.utc) == BASE_TIME
    assert await AlertService.mark_all_as_read(db, user_id) == 0


@pytest.mark.asyncio
async def test_get_unread_count_is_zero_without_alerts(db):
    assert await AlertService.get_unread_count(db, uuid4()) == 0
