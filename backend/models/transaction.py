"""Transaction model."""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from database.connection import Base
import enum


class TransactionType(str, enum.Enum):
    DEPOSIT = "deposit"
    CONVERSION = "conversion"
    WITHDRAWAL = "withdrawal"
    SEND = "send"


class TransactionStatus(str, enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    type = Column(String(20), nullable=False)
    crypto_amount = Column(Float, default=0.0)
    ngn_amount = Column(Float, default=0.0)
    status = Column(String(20), default=TransactionStatus.PENDING.value)
    description = Column(String(500), nullable=True)
    reference = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    user = relationship("User", back_populates="transactions")
