"""Accounts API."""
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.models.user import User
from app.models.investigation import Investigation
from app.models.account import Account
from app.schemas.investigation import AccountResponse

router = APIRouter()


@router.get("/investigations/{investigation_id}/accounts", response_model=List[AccountResponse])
async def list_accounts(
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
        select(Account).where(Account.investigation_id == investigation_id)
    )
    return result.scalars().all()
