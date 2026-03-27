"""Off-ramp schemas — create transaction and status responses."""

from datetime import datetime
from pydantic import BaseModel, Field


class CreateTransactionRequest(BaseModel):
    """Request body for POST /api/transaction/create."""
    quote_id: int = Field(..., description="ID of the rate-lock quote to use")
    asset: str = Field(
        ...,
        pattern="^(USDT|ETH|SOL)$",
        description="Crypto asset being deposited",
    )
    amount: float = Field(..., gt=0, description="Amount of crypto to deposit")
    network: str = Field(
        ...,
        pattern="^(tron|ethereum|solana)$",
        description="Blockchain network (tron, ethereum, solana)",
    )
    # Bank details for NGN payout
    bank_name: str = Field(..., min_length=2, description="Bank name for NGN payout")
    bank_account_number: str = Field(
        ..., min_length=10, max_length=10,
        description="10-digit Nigerian bank account number",
    )
    bank_account_name: str = Field(..., min_length=2, description="Account holder name")


class CreateTransactionResponse(BaseModel):
    """Response after creating an off-ramp transaction."""
    transaction_id: int
    deposit_address: str        # Tatum-generated address for user to send crypto to
    asset: str
    network: str
    amount: float               # Expected crypto amount
    exchange_rate: float        # Locked rate
    ngn_amount: float           # Expected NGN payout
    status: str
    expires_at: datetime        # Rate lock expiry

    model_config = {"from_attributes": True}


class TransactionStatusResponse(BaseModel):
    """Detailed status of an off-ramp transaction."""
    transaction_id: int
    status: str
    asset: str | None = None
    network: str | None = None
    crypto_amount: float
    ngn_amount: float
    exchange_rate: float | None = None
    confirmations: int = 0
    required_confirmations: int | None = None
    slippage_paused: bool = False
    deposit_address: str | None = None
    tx_hash: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
