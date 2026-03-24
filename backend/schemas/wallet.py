"""Wallet schemas."""

from pydantic import BaseModel, Field


class WalletResponse(BaseModel):
    usdt_balance: float
    ngn_balance: float

    model_config = {"from_attributes": True}


class DepositRequest(BaseModel):
    amount: float = Field(..., gt=0, description="Amount of USDT to deposit")


class ConvertRequest(BaseModel):
    amount: float = Field(..., gt=0, description="Amount of USDT to convert to NGN")


class WithdrawRequest(BaseModel):
    amount: float = Field(..., gt=0, description="Amount of NGN to withdraw")
    bank_name: str = Field(..., min_length=2)
    account_number: str = Field(..., min_length=10, max_length=10)
    account_name: str = Field(..., min_length=2)


class SendRequest(BaseModel):
    address: str = Field(..., min_length=30, description="Recipient wallet address")
    amount: float = Field(..., gt=0, description="Amount of USDT to send")
    network: str = Field(default="trc20", description="Blockchain network (trc20, erc20, bep20)")


class ConversionResponse(BaseModel):
    from_amount: float
    to_amount: float
    rate: float
    fee: float
    description: str


class WithdrawResponse(BaseModel):
    reference: str
    amount: float
    status: str
    bank_name: str
    account_name: str
    description: str


class SendResponse(BaseModel):
    tx_hash: str
    amount: float
    fee: float
    network: str
    status: str
    description: str
