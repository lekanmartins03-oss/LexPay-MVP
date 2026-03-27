"""User model."""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship
from database.connection import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password = Column(String(255), nullable=False)
    phone_number = Column(String(20), nullable=True)
    full_name = Column(String(255), nullable=True)

    # Bank account details for NGN payouts
    bank_name = Column(String(100), nullable=True)
    bank_account_number = Column(String(10), nullable=True)
    bank_account_name = Column(String(255), nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    wallet = relationship("Wallet", back_populates="user", uselist=False)
    transactions = relationship("Transaction", back_populates="user", order_by="desc(Transaction.created_at)")
    wallet_addresses = relationship("WalletAddress", back_populates="user")
