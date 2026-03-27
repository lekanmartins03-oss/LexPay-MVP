"""
Off-ramp routes — create transaction, Tatum webhook, and status tracking.
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from database.connection import get_db
from models.user import User
from models.transaction import Transaction
from schemas.offramp import (
    CreateTransactionRequest,
    CreateTransactionResponse,
    TransactionStatusResponse,
)
from services.auth import get_current_user
from services import offramp_service, rate_service

logger = logging.getLogger("lexpay.offramp_routes")

router = APIRouter(prefix="/api", tags=["Off-Ramp"])


@router.post(
    "/transaction/create",
    response_model=CreateTransactionResponse,
    status_code=201,
)
async def create_transaction(
    data: CreateTransactionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Create a pending off-ramp transaction.

    1. Validates the rate-lock quote (must not be expired or used).
    2. Generates a unique deposit address via Tatum API.
    3. Creates a transaction in AWAITING_DEPOSIT status.

    The user should then send the exact crypto amount to the returned
    `deposit_address`.  Once the deposit is detected on-chain, the
    confirmation monitoring begins automatically.
    """
    # Optionally save/update user's bank details for future payouts
    if not current_user.bank_account_number:
        current_user.bank_name = data.bank_name
        current_user.bank_account_number = data.bank_account_number
        current_user.bank_account_name = data.bank_account_name
        db.commit()

    tx = await offramp_service.create_offramp_transaction(
        db=db,
        user_id=current_user.id,
        quote_id=data.quote_id,
        asset=data.asset,
        amount=data.amount,
        network=data.network,
        bank_name=data.bank_name,
        bank_account_number=data.bank_account_number,
        bank_account_name=data.bank_account_name,
    )

    # Get the quote expiry for the response (quote was already validated
    # and marked as used inside create_offramp_transaction)
    from models.rate_quote import RateQuote
    quote = db.query(RateQuote).filter(RateQuote.id == data.quote_id).first()
    expires_at = quote.expires_at if quote else tx.rate_locked_at

    return CreateTransactionResponse(
        transaction_id=tx.id,
        deposit_address=tx.deposit_address,
        asset=tx.asset,
        network=tx.network,
        amount=tx.crypto_amount,
        exchange_rate=tx.exchange_rate,
        ngn_amount=tx.ngn_amount,
        status=tx.status,
        expires_at=expires_at,
    )


@router.post("/webhook/tatum", status_code=200)
async def tatum_webhook(request: Request, db: Session = Depends(get_db)):
    """
    Receive incoming deposit notifications from Tatum.

    Tatum sends a POST request whenever a transaction is detected on a
    subscribed address.  The payload includes the tx hash, amount, and
    destination address.

    Double-Spend Protection:
    The `process_deposit_detection` function enforces a UNIQUE constraint
    on tx_hash.  If the same TxID arrives twice (webhook retry, replay
    attack, etc.), it returns 409 Conflict.
    """
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload.",
        )

    tx_hash = payload.get("txId") or payload.get("transactionId", "")
    deposit_address = payload.get("address", "")
    amount = float(payload.get("amount", 0))

    if not tx_hash or not deposit_address:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing required fields: txId, address.",
        )

    logger.info(
        f"Tatum webhook: tx_hash={tx_hash}, address={deposit_address}, amount={amount}"
    )

    # Record the deposit and begin confirmation tracking.
    # This will raise 409 if the tx_hash has already been processed
    # (double-spend protection).
    tx = offramp_service.process_deposit_detection(
        db=db,
        deposit_address=deposit_address,
        tx_hash=tx_hash,
        amount=amount,
    )

    # Optionally trigger an immediate confirmation check
    try:
        from tasks.blockchain_monitor import monitor_single_transaction
        monitor_single_transaction.delay(tx.id)
    except Exception:
        pass  # Celery not running — periodic task will pick it up

    return {"status": "received", "transaction_id": tx.id}


@router.get(
    "/transaction/{transaction_id}/status",
    response_model=TransactionStatusResponse,
)
async def get_transaction_status(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get the detailed status of an off-ramp transaction."""
    tx = (
        db.query(Transaction)
        .filter(
            Transaction.id == transaction_id,
            Transaction.user_id == current_user.id,
        )
        .first()
    )

    if not tx:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found.",
        )

    return TransactionStatusResponse(
        transaction_id=tx.id,
        status=tx.status,
        asset=tx.asset,
        network=tx.network,
        crypto_amount=tx.crypto_amount,
        ngn_amount=tx.ngn_amount,
        exchange_rate=tx.exchange_rate,
        confirmations=tx.confirmations or 0,
        required_confirmations=tx.required_confirmations,
        slippage_paused=tx.slippage_paused or False,
        deposit_address=tx.deposit_address,
        tx_hash=tx.tx_hash,
        created_at=tx.created_at,
    )
