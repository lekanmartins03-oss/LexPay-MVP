"""
WalletAddress model — stores Tatum-generated deposit addresses.

Each user can have multiple addresses (one per asset/network combination).
Tatum generates these under your master xpub (extended public key).  Each call
to the Tatum "generate address" endpoint returns a new derivation index,
so every address is unique but all funds ultimately flow to wallets you control.
"""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from database.connection import Base


class WalletAddress(Base):
    __tablename__ = "wallet_addresses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    asset = Column(String(10), nullable=False)    # USDT, ETH, SOL
    network = Column(String(10), nullable=False)  # tron, ethereum, solana

    # The blockchain deposit address created via Tatum API
    address = Column(String(128), unique=True, nullable=False, index=True)

    # Tatum subscription ID — used to manage the webhook that watches
    # this address for incoming transactions
    tatum_subscription_id = Column(String(100), nullable=True)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    user = relationship("User", back_populates="wallet_addresses")
