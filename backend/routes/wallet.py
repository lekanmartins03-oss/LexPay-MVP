"""
Wallet routes — balance, deposit, convert, withdraw, send.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database.connection import get_db
from models.user import User
from schemas.wallet import (
    WalletResponse,
    DepositRequest,
    ConvertRequest,
    WithdrawRequest,
    SendRequest,
    ConversionResponse,
    WithdrawResponse,
    SendResponse,
)
from services.auth import get_current_user
from services import wallet as wallet_service

router = APIRouter(prefix="/api/wallet", tags=["Wallet"])


@router.get("", response_model=WalletResponse)
async def get_wallet(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get the current user's wallet balances."""
    w = wallet_service.get_wallet(db, current_user.id)
    return WalletResponse.model_validate(w)


@router.post("/deposit", response_model=WalletResponse, status_code=201)
async def deposit(
    data: DepositRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Simulate a USDT deposit."""
    wallet_service.deposit_usdt(db, current_user.id, data.amount)
    w = wallet_service.get_wallet(db, current_user.id)
    return WalletResponse.model_validate(w)


@router.post("/convert", response_model=ConversionResponse)
async def convert(
    data: ConvertRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Convert USDT to NGN."""
    result = wallet_service.convert_usdt_to_ngn(db, current_user.id, data.amount)
    return ConversionResponse(**result)


@router.post("/withdraw", response_model=WithdrawResponse)
async def withdraw(
    data: WithdrawRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Withdraw NGN to a bank account."""
    result = wallet_service.withdraw_ngn(
        db,
        current_user.id,
        data.amount,
        data.bank_name,
        data.account_number,
        data.account_name,
    )
    return WithdrawResponse(**result)


@router.post("/send", response_model=SendResponse)
async def send(
    data: SendRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Send USDT to an external wallet."""
    result = wallet_service.send_crypto(
        db,
        current_user.id,
        data.address,
        data.amount,
        data.network,
    )
    return SendResponse(**result)
