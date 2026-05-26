from datetime import date, datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


# ─── Investigation ────────────────────────────────────────────────────────────

class InvestigationCreate(BaseModel):
    name: str
    description: Optional[str] = None


class InvestigationUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


class InvestigationResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    status: str
    risk_score: float
    summary: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ─── Transaction ──────────────────────────────────────────────────────────────

class TransactionFlagResponse(BaseModel):
    id: UUID
    flag_type: str
    severity: str
    confidence: float
    description: Optional[str]

    model_config = {"from_attributes": True}


class TransactionResponse(BaseModel):
    id: UUID
    txn_date: Optional[date]
    description: Optional[str]
    debit: float
    credit: float
    balance: Optional[float]
    counterparty_name: Optional[str]
    counterparty_account: Optional[str]
    channel: Optional[str]
    reference: Optional[str]
    risk_score: float
    flags: List[TransactionFlagResponse] = []

    model_config = {"from_attributes": True}


# ─── Account ──────────────────────────────────────────────────────────────────

class AccountResponse(BaseModel):
    id: UUID
    account_number: Optional[str]
    account_holder: Optional[str]
    bank_name: Optional[str]
    account_type: Optional[str]
    total_credit: float
    total_debit: float
    risk_score: float

    model_config = {"from_attributes": True}


# ─── Alert ────────────────────────────────────────────────────────────────────

class AlertResponse(BaseModel):
    id: UUID
    alert_type: str
    severity: str
    title: str
    description: Optional[str]
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Pagination ───────────────────────────────────────────────────────────────

class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    page_size: int
    total_pages: int
