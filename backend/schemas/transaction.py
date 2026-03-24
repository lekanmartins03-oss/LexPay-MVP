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
    created_at: datetime

    model_config = {"from_attributes": True}
