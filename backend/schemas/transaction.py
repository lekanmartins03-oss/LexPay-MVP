"""Transaction schemas."""

from datetime import datetime
from pydantic import BaseModel


class TransactionResponse(BaseModel):
    id: int
    type: str
    crypto_amount: float
    ngn_amount: float
    status: str
    description: str | None = None
    reference: str | None = None
    tx_hash: str | None = None
    asset: str | None = None
    network: str | None = None
    confirmations: int = 0
    exchange_rate: float | None = None
    slippage_paused: bool = False
    created_at: datetime

    model_config = {"from_attributes": True}
