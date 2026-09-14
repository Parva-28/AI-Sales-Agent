"""
Notifications router — in-app alerts (new leads, hot prospects, callbacks,
campaign status, approvals).
"""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import CurrentUser, get_current_user
from app.core.serializers import notification_out
from app.db import get_db
from app.models.db_models import Notification

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
async def list_notifications(unreadOnly: bool = False, current: CurrentUser = Depends(get_current_user),
                             db: AsyncSession = Depends(get_db)):
    q = select(Notification).where(Notification.tenant_id == current.tenant_id)
    if unreadOnly:
        q = q.where(Notification.read.is_(False))
    rows = (await db.execute(q.order_by(Notification.created_at.desc()).limit(50))).scalars().all()
    unread = (await db.execute(select(func.count(Notification.id)).where(
        Notification.tenant_id == current.tenant_id, Notification.read.is_(False)))).scalar_one()
    return {"items": [notification_out(n) for n in rows], "unread": unread}


@router.post("/{notification_id}/read", status_code=204)
async def mark_read(notification_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(update(Notification).where(Notification.id == notification_id,
                                                Notification.tenant_id == current.tenant_id).values(read=True))
    await db.commit()


@router.post("/read-all", status_code=204)
async def mark_all_read(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(update(Notification).where(Notification.tenant_id == current.tenant_id).values(read=True))
    await db.commit()
