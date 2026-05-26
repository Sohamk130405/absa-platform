"""Alerts API."""
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.models.user import User
from app.models.investigation import Investigation
from app.models.alert import Alert
from app.schemas.investigation import AlertResponse

router = APIRouter()


@router.get("/investigations/{investigation_id}/alerts", response_model=List[AlertResponse])
async def list_alerts(
    investigation_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    inv = await db.execute(
        select(Investigation).where(
            Investigation.id == investigation_id,
            Investigation.user_id == current_user.id,
        )
    )
    if not inv.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Investigation not found")

    result = await db.execute(
        select(Alert)
        .where(Alert.investigation_id == investigation_id)
        .order_by(Alert.created_at.desc())
    )
    return result.scalars().all()


@router.patch("/alerts/{alert_id}/read", response_model=AlertResponse)
async def mark_alert_read(
    alert_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.is_read = True
    await db.flush()
    await db.refresh(alert)
    return alert
