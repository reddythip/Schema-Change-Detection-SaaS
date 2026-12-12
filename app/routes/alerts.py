from __future__ import annotations

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.exceptions import ResourceNotFoundError
from app.db.database import get_db
from app.db.models import Alert, User
from app.schemas import AlertList, AlertResponse, AlertUpdate
from app.services.alert_service import AlertService

router = APIRouter(prefix="/alerts", tags=["alerts"])
logger = logging.getLogger(__name__)


@router.get("", response_model=AlertList)
async def list_alerts(
    page: int = 1,
    limit: int = 50,
    is_read: str | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Return paginated alerts for the authenticated user."""
    read_filter: bool | None = None
    if is_read == "true":
        read_filter = True
    elif is_read == "false":
        read_filter = False
    offset = (page - 1) * limit
    items, total = await AlertService.get_user_alerts(
        db, user.id, read_filter, limit, offset
    )
    unread = await AlertService.get_unread_count(db, user.id)
    return AlertList(
        items=[AlertResponse.model_validate(a) for a in items],
        total=total,
        page=page,
        page_size=limit,
        has_next=(offset + limit) < total,
        unread_count=unread,
    )


@router.get("/unread-count")
async def unread_count(
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
):
    """Return the number of unread alerts."""
    return {"unread_count": await AlertService.get_unread_count(db, user.id)}


@router.put("/mark-all-read")
async def mark_all_read(
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
):
    """Mark every unread alert as read."""
    count = await AlertService.mark_all_as_read(db, user.id)
    return {"updated_count": count}


@router.put("/{alert_id}", response_model=AlertResponse)
async def update_alert(
    alert_id: UUID,
    body: AlertUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Update read status of a specific alert."""
    if body.is_read:
        return await AlertService.mark_as_read(db, alert_id, user.id)
    # Unread: reset flag
    alert = await db.scalar(
        select(Alert).where(Alert.id == alert_id, Alert.user_id == user.id)
    )
    if not alert:
        raise ResourceNotFoundError("Alert not found")
    alert.is_read = False
    alert.read_at = None
    await db.commit()
    await db.refresh(alert)
    return alert


@router.delete("/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_alert(
    alert_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Delete an alert permanently."""
    alert = await db.scalar(
        select(Alert).where(Alert.id == alert_id, Alert.user_id == user.id)
    )
    if not alert:
        raise ResourceNotFoundError("Alert not found")
    await db.delete(alert)
    await db.commit()
