"""
Transaction model — tracks the full lifecycle of a crypto-to-NGN off-ramp.

Status flow:
  AWAITING_DEPOSIT → DETECTING → CONFIRMING → CONFIRMED → DISBURSING → COMPLETED
                                                       ↘ PAUSED (slippage)
  Any stage may transition to FAILED on unrecoverable errors.
"""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from database.connection import Base
import enum


class TransactionType(str, enum.Enum):
    DEPOSIT = "deposit"
    CONVERSION = "conversion"
    WITHDRAWAL = "withdrawal"
    SEND = "send"
    OFFRAMP = "offramp"  # New: crypto-to-NGN off-ramp


class TransactionStatus(str, enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    # ── Off-ramp specific statuses ──────────────────────────
    AWAITING_DEPOSIT = "awaiting_deposit"  # Deposit address generated, waiting for funds
    DETECTING = "detecting"                # Tx seen on-chain but 0 confirmations
    CONFIRMING = "confirming"              # Confirmations in progress
    CONFIRMED = "confirmed"                # Required confirmations met
    DISBURSING = "disbursing"              # Paystack payout in flight
    PAUSED = "paused"                      # Slippage guard triggered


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

    # ── Off-ramp / blockchain fields ────────────────────────

    # The on-chain transaction hash.  UNIQUE constraint prevents double-spend:
    # if the same TxID arrives twice (e.g. replayed webhook), the INSERT will
    # raise IntegrityError and we reject the duplicate.
    tx_hash = Column(String(128), unique=True, nullable=True, index=True)

    asset = Column(String(10), nullable=True)    # USDT, ETH, SOL
    network = Column(String(10), nullable=True)  # tron, ethereum, solana

    # Confirmation tracking — the Celery worker increments this value each
    # poll cycle.  Payout is blocked until confirmations >= required_confirmations.
    confirmations = Column(Integer, default=0)
    required_confirmations = Column(Integer, nullable=True)

    # Exchange rate locked at transaction creation time
    exchange_rate = Column(Float, nullable=True)
    rate_locked_at = Column(DateTime, nullable=True)

    # Slippage guard — set to True if NGN value drops >2% during confirmation
    # wait.  An admin must manually review and clear this flag.
    slippage_paused = Column(Boolean, default=False)

    # Tatum-generated deposit address for this specific transaction
    deposit_address = Column(String(128), nullable=True)

    # Paystack transfer code / reference for the NGN disbursement
    paystack_transfer_code = Column(String(100), nullable=True)

    # Relationships
    user = relationship("User", back_populates="transactions")
