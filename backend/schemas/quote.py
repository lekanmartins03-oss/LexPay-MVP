"""Quote schemas — rate lock request and response."""

from datetime import datetime
from pydantic import BaseModel, Field


class QuoteRequest(BaseModel):
    """Request body for POST /api/quote."""
    asset: str = Field(
        ...,
        pattern="^(USDT|ETH|SOL)$",
        description="Crypto asset to convert (USDT, ETH, or SOL)",
    )
    amount: float = Field(..., gt=0, description="Amount of crypto to convert")


class QuoteResponse(BaseModel):
    """Rate-lock object returned to the client."""
    quote_id: int
    asset: str
    amount: float
    exchange_rate: float        # Raw market rate
    fee_percent: float          # e.g. 0.015 (1.5%)
    fee_amount: float           # Fee in crypto terms
    final_rate: float           # Rate after fee
    ngn_amount: float           # Amount in NGN the user will receive
    expires_at: datetime
    valid_for_seconds: int      # Remaining seconds until expiry

    model_config = {"from_attributes": True}
