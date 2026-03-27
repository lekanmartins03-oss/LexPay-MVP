"""
Off-ramp orchestration service — ties together Tatum, Paystack, and rate logic.

This module contains the high-level business logic for the crypto-to-NGN flow:
  1. create_offramp_transaction() — validates a quote, generates a deposit
     address via Tatum, and creates a PENDING transaction.
  2. process_deposit_detection() — called when a blockchain tx is detected;
     records the tx_hash (with double-spend protection) and begins
     confirmation tracking.
  3. process_confirmation_update() — called periodically by the Celery worker;
     updates the confirmation count and transitions to CONFIRMED when the
     threshold is met.
  4. trigger_disbursement() — called once CONFIRMED; checks slippage, then
     initiates a Paystack bank transfer.
"""

import logging
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from config import get_settings
from models.transaction import Transaction, TransactionType, TransactionStatus
from models.wallet_address import WalletAddress
from services import rate_service, tatum_service, paystack_service

logger = logging.getLogger("lexpay.offramp_service")
settings = get_settings()


def _generate_ref(prefix: str = "OFF") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12].upper()}"


async def create_offramp_transaction(
    db: Session,
    user_id: int,
    quote_id: int,
    asset: str,
    amount: float,
    network: str,
    bank_name: str,
    bank_account_number: str,
    bank_account_name: str,
) -> Transaction:
    """
    Create a new off-ramp transaction.

    Steps:
      1. Validate the rate-lock quote (not expired, not used).
      2. Generate a unique deposit address via Tatum API.
      3. Subscribe to Tatum webhooks for that address.
      4. Create a Transaction record in AWAITING_DEPOSIT status.
      5. Mark the quote as used.
    """
    # ── 1. Validate the quote ───────────────────────────────
    quote = rate_service.validate_quote(db, quote_id)

    if quote.asset != asset:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Quote asset mismatch: quote is for {quote.asset}, request is for {asset}",
        )

    # Calculate expected NGN payout
    ngn_amount = amount * quote.final_rate
    required_confirmations = settings.get_required_confirmations(network)

    # ── 2. Generate deposit address via Tatum ───────────────
    # Tatum creates a new HD wallet derivation — a fresh, unique address
    # that the user sends crypto to.  All funds ultimately end up in
    # addresses controlled by our master xpub.
    tatum_result = await tatum_service.generate_deposit_address(asset, network)
    deposit_address = tatum_result.get("address", f"placeholder_{uuid.uuid4().hex[:16]}")

    # ── 3. Subscribe to Tatum webhooks ──────────────────────
    webhook_url = f"{settings.WEBHOOK_BASE_URL}/api/webhook/tatum"
    subscription_id = await tatum_service.subscribe_to_address(
        deposit_address, network, webhook_url
    )

    # Save the wallet address record
    wallet_addr = WalletAddress(
        user_id=user_id,
        asset=asset,
        network=network,
        address=deposit_address,
        tatum_subscription_id=subscription_id,
    )
    db.add(wallet_addr)

    # ── 4. Create the transaction ───────────────────────────
    tx = Transaction(
        user_id=user_id,
        type=TransactionType.OFFRAMP.value,
        crypto_amount=amount,
        ngn_amount=ngn_amount,
        status=TransactionStatus.AWAITING_DEPOSIT.value,
        description=f"Off-ramp: {amount:.4f} {asset} → ₦{ngn_amount:,.0f}",
        reference=_generate_ref(),
        asset=asset,
        network=network,
        confirmations=0,
        required_confirmations=required_confirmations,
        exchange_rate=quote.final_rate,
        rate_locked_at=datetime.now(timezone.utc),
        deposit_address=deposit_address,
    )
    db.add(tx)

    # ── 5. Mark quote as consumed ───────────────────────────
    quote.is_used = True

    db.commit()
    db.refresh(tx)

    logger.info(
        f"Off-ramp tx #{tx.id} created: {amount} {asset} on {network}, "
        f"deposit_addr={deposit_address}, expected_ngn=₦{ngn_amount:,.0f}"
    )
    return tx


def process_deposit_detection(
    db: Session,
    deposit_address: str,
    tx_hash: str,
    amount: float,
) -> Transaction:
    """
    Called when a blockchain deposit is detected (via Tatum webhook or polling).

    Double-Spend Protection:
    The tx_hash column has a UNIQUE constraint.  If an attacker (or a webhook
    retry) sends the same tx_hash again, the UPDATE/INSERT will fail with an
    IntegrityError and we return a 409 Conflict.  This guarantees a single
    TxID can never be processed twice.
    """
    # Find the pending transaction for this deposit address
    tx = (
        db.query(Transaction)
        .filter(
            Transaction.deposit_address == deposit_address,
            Transaction.status.in_([
                TransactionStatus.AWAITING_DEPOSIT.value,
                TransactionStatus.DETECTING.value,
            ]),
        )
        .first()
    )

    if not tx:
        logger.warning(f"No pending transaction for address {deposit_address}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No pending transaction found for this deposit address.",
        )

    # ── Double-spend protection ─────────────────────────────
    # Check if this tx_hash has already been recorded in any transaction.
    # The UNIQUE constraint on tx_hash is our primary defense, but we also
    # do an explicit check for a clearer error message.
    existing = db.query(Transaction).filter(Transaction.tx_hash == tx_hash).first()
    if existing:
        logger.warning(f"Double-spend attempt: tx_hash={tx_hash} already exists (tx #{existing.id})")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This transaction hash has already been processed.",
        )

    try:
        tx.tx_hash = tx_hash
        tx.crypto_amount = amount  # Update with actual on-chain amount
        tx.status = TransactionStatus.CONFIRMING.value
        tx.confirmations = 0
        db.commit()
        db.refresh(tx)
    except IntegrityError:
        db.rollback()
        logger.warning(f"IntegrityError (double-spend): tx_hash={tx_hash}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This transaction hash has already been processed.",
        )

    logger.info(f"Deposit detected for tx #{tx.id}: tx_hash={tx_hash}, amount={amount}")
    return tx


def process_confirmation_update(
    db: Session,
    transaction_id: int,
    confirmations: int,
) -> Transaction:
    """
    Update the confirmation count for a transaction.

    Called by the Celery blockchain_monitor worker.  The worker polls Tatum
    for the latest confirmation count and passes it here.

    The payout is NOT triggered until:
      confirmations >= required_confirmations

    This ensures we wait for sufficient on-chain finality before disbursing,
    protecting against blockchain re-orgs that could reverse a transaction.
    """
    tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not tx:
        return None

    tx.confirmations = confirmations

    if confirmations >= (tx.required_confirmations or 3):
        # Transaction is now fully confirmed — safe to disburse
        tx.status = TransactionStatus.CONFIRMED.value
        logger.info(
            f"Tx #{tx.id} CONFIRMED: {confirmations}/{tx.required_confirmations} confirmations"
        )
    else:
        tx.status = TransactionStatus.CONFIRMING.value
        logger.info(
            f"Tx #{tx.id} confirming: {confirmations}/{tx.required_confirmations}"
        )

    db.commit()
    db.refresh(tx)
    return tx


async def trigger_disbursement(db: Session, transaction_id: int) -> Transaction:
    """
    Disburse NGN to the user's bank account via Paystack.

    Called by the Celery disbursement worker ONLY after the transaction
    reaches CONFIRMED status.

    Slippage Guard:
    Before sending money, we re-fetch the current exchange rate and compare
    it to the rate that was locked at transaction creation.  If the NGN value
    has dropped by more than 2% (configurable), we PAUSE the transaction and
    alert the admin rather than disbursing at a loss.
    """
    tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not tx:
        logger.error(f"Disbursement: tx #{transaction_id} not found")
        return None

    if tx.status != TransactionStatus.CONFIRMED.value:
        logger.warning(f"Disbursement: tx #{tx.id} is not CONFIRMED (status={tx.status})")
        return tx

    # ── Slippage check ──────────────────────────────────────
    # Re-fetch the live rate and compare against the locked rate.
    # If NGN value dropped >2%, pause and alert admin.
    is_slipping = await rate_service.check_slippage(tx.exchange_rate, tx.asset)
    if is_slipping:
        tx.status = TransactionStatus.PAUSED.value
        tx.slippage_paused = True
        db.commit()
        db.refresh(tx)
        logger.warning(
            f"SLIPPAGE GUARD: Tx #{tx.id} paused. Locked rate={tx.exchange_rate}, "
            f"current rate has drifted >2%. Admin review required."
        )
        # TODO: Send admin notification (email, Slack, etc.)
        return tx

    # ── Initiate Paystack transfer ──────────────────────────
    tx.status = TransactionStatus.DISBURSING.value
    db.commit()

    user = tx.user
    amount_kobo = int(tx.ngn_amount * 100)  # Paystack expects kobo

    try:
        # Create Paystack recipient from user's bank details
        recipient_code = await paystack_service.create_transfer_recipient(
            bank_code=user.bank_name or "",  # In production, map bank_name → Paystack bank_code
            account_number=user.bank_account_number or "",
            account_name=user.bank_account_name or user.full_name or "",
        )

        # Initiate the bank transfer
        transfer_result = await paystack_service.initiate_transfer(
            amount_kobo=amount_kobo,
            recipient_code=recipient_code,
            reference=tx.reference,
        )

        tx.paystack_transfer_code = transfer_result.get("transfer_code", "")
        tx.status = TransactionStatus.COMPLETED.value
        tx.description = (
            f"Off-ramp complete: {tx.crypto_amount:.4f} {tx.asset} → "
            f"₦{tx.ngn_amount:,.0f} sent to {user.bank_account_name}"
        )
        db.commit()
        db.refresh(tx)

        logger.info(
            f"Disbursement complete: tx #{tx.id}, "
            f"₦{tx.ngn_amount:,.0f} → {user.bank_account_name}"
        )

    except Exception as e:
        tx.status = TransactionStatus.FAILED.value
        tx.description = f"Disbursement failed: {str(e)}"
        db.commit()
        db.refresh(tx)
        logger.error(f"Disbursement failed for tx #{tx.id}: {e}")

    return tx
