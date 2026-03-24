"""Wallet model."""

from sqlalchemy import Column, Integer, Float, ForeignKey
from sqlalchemy.orm import relationship
from database.connection import Base


class Wallet(Base):
    __tablename__ = "wallets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    usdt_balance = Column(Float, default=0.0, nullable=False)
    ngn_balance = Column(Float, default=0.0, nullable=False)

    # Relationships
    user = relationship("User", back_populates="wallet")
