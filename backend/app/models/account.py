import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    investigation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("investigations.id"), nullable=False)
    account_number: Mapped[str] = mapped_column(String(100), nullable=True)
    account_holder: Mapped[str] = mapped_column(String(512), nullable=True)
    bank_name: Mapped[str] = mapped_column(String(255), nullable=True)
    ifsc_code: Mapped[str] = mapped_column(String(20), nullable=True)
    account_type: Mapped[str] = mapped_column(String(50), nullable=True)
    total_credit: Mapped[float] = mapped_column(Float, default=0.0)
    total_debit: Mapped[float] = mapped_column(Float, default=0.0)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    investigation = relationship("Investigation", back_populates="accounts")
    transactions = relationship("Transaction", back_populates="account")
