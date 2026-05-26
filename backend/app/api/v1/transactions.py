"""Transactions API — list, filter, paginate."""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.models.user import User
from app.models.investigation import Investigation
from app.models.transaction import Transaction, TransactionFlag
from app.schemas.investigation import TransactionResponse
from sqlalchemy.orm import selectinload

router = APIRouter()


@router.get("/investigations/{investigation_id}/transactions", response_model=List[TransactionResponse])
async def list_transactions(
    investigation_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    min_risk: Optional[float] = Query(None, ge=0, le=100),
    channel: Optional[str] = None,
    flag_type: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    # Verify ownership
    inv_result = await db.execute(
        select(Investigation).where(
            Investigation.id == investigation_id,
            Investigation.user_id == current_user.id,
        )
    )
    if not inv_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Investigation not found")

    from app.models.statement import Statement
    q = (
        select(Transaction)
        .join(Statement, Transaction.statement_id == Statement.id)
        .where(Statement.investigation_id == investigation_id)
        .options(selectinload(Transaction.flags))
        .order_by(Transaction.txn_date.desc().nullslast(), Transaction.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    if min_risk is not None:
        q = q.where(Transaction.risk_score >= min_risk)
    if channel:
        q = q.where(Transaction.channel == channel.upper())

    result = await db.execute(q)
    return result.scalars().all()


@router.get("/transactions/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(
    transaction_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    result = await db.execute(
        select(Transaction)
        .options(selectinload(Transaction.flags))
        .where(Transaction.id == transaction_id)
    )
    txn = result.scalar_one_or_none()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return txn
