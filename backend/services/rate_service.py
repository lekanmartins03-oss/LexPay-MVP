"""
Rate service — fetches live exchange rates and manages quote objects.

Rate sources (in priority order):
1. Binance API  — GET /api/v3/ticker/price
2. CoinGecko    — GET /api/v3/simple/price (fallback)

The 1.5 % service fee is applied on top of the raw market rate.
"""

import logging
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from config import get_settings
from models.rate_quote import RateQuote

logger = logging.getLogger("lexpay.rate_service")
settings = get_settings()

# ── Symbol mapping for Binance ──────────────────────────────
# Binance uses trading pairs like USDTNGN, ETHUSDT, etc.
BINANCE_SYMBOLS = {
    "USDT": "USDTNGN",   # Direct USDT → NGN pair
    "ETH": "ETHUSDT",     # ETH → USDT, then USDT → NGN
    "SOL": "SOLUSDT",     # SOL → USDT, then USDT → NGN
}

# CoinGecko asset IDs (fallback)
COINGECKO_IDS = {
    "USDT": "tether",
    "ETH": "ethereum",
    "SOL": "solana",
}


async def fetch_live_rate(asset: str) -> float:
    """
    Fetch the current NGN exchange rate for the given crypto asset.

    For USDT: fetch the USDT/NGN pair directly from Binance.
    For ETH/SOL: fetch the asset/USDT rate, then multiply by USDT/NGN
    to get the final NGN value of 1 unit of that asset.

    Falls back to CoinGecko if Binance is unavailable.
    """
    try:
        return await _fetch_from_binance(asset)
    except Exception as e:
        logger.warning(f"Binance rate fetch failed for {asset}: {e}. Trying CoinGecko.")
        try:
            return await _fetch_from_coingecko(asset)
        except Exception as e2:
            logger.error(f"CoinGecko rate fetch also failed for {asset}: {e2}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Unable to fetch exchange rates. Please try again later.",
            )


async def _fetch_from_binance(asset: str) -> float:
    """Fetch rate from Binance public API (no auth required)."""
    async with httpx.AsyncClient(timeout=10) as client:
        if asset == "USDT":
            # Direct USDT/NGN pair
            resp = await client.get(
                "https://api.binance.com/api/v3/ticker/price",
                params={"symbol": "USDTNGN"},
            )
            resp.raise_for_status()
            return float(resp.json()["price"])
        else:
            # Two-step: get asset/USDT rate, then USDT/NGN rate
            symbol = BINANCE_SYMBOLS[asset]
            resp_asset = await client.get(
                "https://api.binance.com/api/v3/ticker/price",
                params={"symbol": symbol},
            )
            resp_asset.raise_for_status()
            asset_usdt_rate = float(resp_asset.json()["price"])

            resp_usdt = await client.get(
                "https://api.binance.com/api/v3/ticker/price",
                params={"symbol": "USDTNGN"},
            )
            resp_usdt.raise_for_status()
            usdt_ngn_rate = float(resp_usdt.json()["price"])

            # 1 ETH = X USDT, 1 USDT = Y NGN → 1 ETH = X*Y NGN
            return asset_usdt_rate * usdt_ngn_rate


async def _fetch_from_coingecko(asset: str) -> float:
    """Fallback: fetch NGN price from CoinGecko free API."""
    coin_id = COINGECKO_IDS.get(asset)
    if not coin_id:
        raise ValueError(f"Unknown asset: {asset}")

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(
            "https://api.coingecko.com/api/v3/simple/price",
            params={"ids": coin_id, "vs_currencies": "ngn"},
        )
        resp.raise_for_status()
        data = resp.json()
        return float(data[coin_id]["ngn"])


async def create_quote(
    db: Session, asset: str, amount: float, user_id: int | None = None
) -> RateQuote:
    """
    Create a rate-lock quote:
      1. Fetch live rate from Binance (or CoinGecko fallback).
      2. Apply 1.5% fee.
      3. Store in DB with a 10-minute TTL.
    """
    exchange_rate = await fetch_live_rate(asset)
    fee_percent = settings.CONVERSION_FEE_PERCENT
    # final_rate is what the user actually receives per unit of crypto
    final_rate = exchange_rate * (1 - fee_percent)

    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.RATE_LOCK_TTL_MINUTES
    )

    quote = RateQuote(
        user_id=user_id,
        asset=asset,
        exchange_rate=exchange_rate,
        fee_percent=fee_percent,
        final_rate=final_rate,
        expires_at=expires_at,
        is_used=False,
    )
    db.add(quote)
    db.commit()
    db.refresh(quote)

    logger.info(
        f"Quote #{quote.id} created: {asset} rate={exchange_rate:.2f}, "
        f"final={final_rate:.2f}, expires={expires_at.isoformat()}"
    )
    return quote


def validate_quote(db: Session, quote_id: int) -> RateQuote:
    """
    Validate a quote before using it for a transaction.
    Raises HTTP 400 if the quote is expired, already used, or not found.
    """
    quote = db.query(RateQuote).filter(RateQuote.id == quote_id).first()
    if not quote:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quote not found",
        )
    if quote.is_used:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This quote has already been used",
        )
    # Handle both timezone-aware and naive datetimes (SQLite returns naive)
    expires = quote.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) > expires:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This quote has expired. Please request a new one.",
        )
    return quote


async def check_slippage(exchange_rate_locked: float, asset: str) -> bool:
    """
    Compare the current market rate against the locked rate.
    Returns True if the NGN value has dropped by more than the
    slippage threshold (default 2%), meaning the payout should be paused.
    """
    try:
        current_rate = await fetch_live_rate(asset)
    except Exception:
        # If we can't fetch the rate, err on the side of caution
        logger.error("Cannot fetch current rate for slippage check — pausing")
        return True

    drift = (exchange_rate_locked - current_rate) / exchange_rate_locked

    if drift > settings.SLIPPAGE_THRESHOLD_PERCENT:
        logger.warning(
            f"Slippage guard triggered: locked={exchange_rate_locked:.2f}, "
            f"current={current_rate:.2f}, drift={drift:.4f}"
        )
        return True

    return False
