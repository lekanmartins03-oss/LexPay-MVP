"""
RateQuote model — "Rate Lock" objects valid for a limited time.

When a user requests a quote (POST /api/quote), we fetch the live rate from
Binance/CoinGecko, apply the 1.5% service fee, and store the result here.
The quote expires after RATE_LOCK_TTL_MINUTES (default 10).  When the user
creates a transaction, we validate that the quote hasn't expired and hasn't
already been consumed.
"""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey, Boolean
from database.connection import Base


class RateQuote(Base):
    __tablename__ = "rate_quotes"

    id = Column(Integer, primary_key=True, index=True)

    # Nullable — allows anonymous quotes before login
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    asset = Column(String(10), nullable=False)       # USDT, ETH, SOL
    exchange_rate = Column(Float, nullable=False)     # Raw market rate (e.g. 1 USDT = ₦1580)
    fee_percent = Column(Float, nullable=False)       # Applied fee (e.g. 0.015 = 1.5%)
    final_rate = Column(Float, nullable=False)        # Rate after fee deduction

    expires_at = Column(DateTime, nullable=False)     # Quote is invalid after this time
    is_used = Column(Boolean, default=False)          # Marked True once consumed by a transaction

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
