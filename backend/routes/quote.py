"""
Quote routes — rate lock for crypto-to-NGN conversion.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database.connection import get_db
from models.user import User
from schemas.quote import QuoteRequest, QuoteResponse
from services.auth import get_current_user
from services import rate_service

router = APIRouter(prefix="/api", tags=["Quote"])


@router.post("/quote", response_model=QuoteResponse, status_code=201)
async def create_quote(
    data: QuoteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Fetch a live exchange rate and return a Rate Lock object valid for 10 minutes.

    The rate is sourced from Binance (primary) or CoinGecko (fallback).
    A 1.5% service fee is applied. The resulting `quote_id` should be passed
    to POST /api/transaction/create to lock in this rate for the conversion.
    """
    quote = await rate_service.create_quote(
        db=db,
        asset=data.asset,
        amount=data.amount,
        user_id=current_user.id,
    )

    now = datetime.now(timezone.utc)
    # Handle both timezone-aware and naive datetimes (SQLite returns naive)
    expires = quote.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    valid_for = max(0, int((expires - now).total_seconds()))
    fee_amount = data.amount * quote.fee_percent

    return QuoteResponse(
        quote_id=quote.id,
        asset=quote.asset,
        amount=data.amount,
        exchange_rate=quote.exchange_rate,
        fee_percent=quote.fee_percent,
        fee_amount=fee_amount,
        final_rate=quote.final_rate,
        ngn_amount=data.amount * quote.final_rate,
        expires_at=quote.expires_at,
        valid_for_seconds=valid_for,
    )
