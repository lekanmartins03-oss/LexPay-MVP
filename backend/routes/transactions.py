"""
Transaction routes — list and filter transactions.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from database.connection import get_db
from models.user import User
from schemas.transaction import TransactionResponse
from services.auth import get_current_user
from services import wallet as wallet_service

router = APIRouter(prefix="/api/transactions", tags=["Transactions"])


@router.get("", response_model=list[TransactionResponse])
async def get_transactions(
    type: str | None = Query(None, description="Filter by type: deposit, conversion, withdrawal, send"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get the current user's transaction history."""
    txs = wallet_service.get_transactions(db, current_user.id, type)
    return [TransactionResponse.model_validate(tx) for tx in txs]
