from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ResourceNotFoundError
from app.db.models import Alert, AlertType, Severity

logger = logging.getLogger(__name__)


class AlertService:
    """CRUD operations for user alert notifications."""

    @staticmethod
    async def create_alert(
        db: AsyncSession,
        user_id: UUID,
        title: str,
        message: str,
        severity: str = "info",
        alert_type: str = "schema_change",
        schema_change_id: UUID | None = None,
    ) -> Alert:
        """Persist a new alert record and return it."""
        alert = Alert(
            user_id=user_id,
            title=title,
            message=message,
            severity=Severity(severity),
            alert_type=AlertType(alert_type),
            schema_change_id=schema_change_id,
        )
        db.add(alert)
        await db.commit()
        await db.refresh(alert)
        logger.info("Alert created for user %s: %s", user_id, title)
        return alert

    @staticmethod
    async def get_user_alerts(
        db: AsyncSession,
        user_id: UUID,
        is_read: bool | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Alert], int]:
        """Return paginated alerts and total count for a user."""
        q = select(Alert).where(Alert.user_id == user_id)
        if is_read is not None:
            q = q.where(Alert.is_read == is_read)
        total = await db.scalar(select(func.count()).select_from(q.subquery()))
        rows = await db.scalars(
            q.order_by(Alert.sent_at.desc()).limit(limit).offset(offset)
        )
        return list(rows), total or 0

    @staticmethod
    async def mark_as_read(db: AsyncSession, alert_id: UUID, user_id: UUID) -> Alert:
        """Mark a single alert as read; raise 404 if not owned by user."""
        alert: Alert | None = await db.scalar(
            select(Alert).where(Alert.id == alert_id, Alert.user_id == user_id)
        )
        if alert is None:
            raise ResourceNotFoundError("Alert not found")
        alert.is_read = True
        alert.read_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(alert)
        return alert

    @staticmethod
    async def mark_all_as_read(db: AsyncSession, user_id: UUID) -> int:
        """Mark every unread alert for the user as read; return updated count."""
        result = await db.execute(
            update(Alert)
            .where(Alert.user_id == user_id, Alert.is_read.is_(False))
            .values(is_read=True, read_at=datetime.now(timezone.utc))
        )
        await db.commit()
        return result.rowcount  # type: ignore[return-value]

    @staticmethod
    async def get_unread_count(db: AsyncSession, user_id: UUID) -> int:
        """Return the number of unread alerts for a user."""
        count = await db.scalar(
            select(func.count()).where(
                Alert.user_id == user_id, Alert.is_read.is_(False)
            )
        )
        return count or 0
