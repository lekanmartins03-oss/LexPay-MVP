"""
Disbursement task — sends NGN to the user's bank account via Paystack.

This task is queued by the blockchain_monitor worker ONLY after a transaction
reaches the CONFIRMED status (i.e. sufficient on-chain confirmations).

Before sending money, it performs a slippage check:
  • Re-fetches the current exchange rate.
  • Compares it against the rate locked at transaction creation.
  • If the NGN value has dropped by more than 2%, the transaction is PAUSED
    and an admin alert is triggered.  No money is sent.
  • If slippage is within tolerance, the Paystack transfer proceeds normally.

This two-stage approach (confirm → check slippage → disburse) ensures:
  1. We never pay out on an unconfirmed (potentially reversed) transaction.
  2. We never pay out more NGN than the current market value warrants.
"""

import logging
import asyncio

from celery_app import celery_app
from database.connection import SessionLocal
from models.transaction import Transaction, TransactionStatus
from services import offramp_service

logger = logging.getLogger("lexpay.disbursement")


@celery_app.task(
    name="tasks.disbursement.process_disbursement",
    bind=True,
    max_retries=3,
    default_retry_delay=60,  # Retry after 60 seconds on failure
)
def process_disbursement(self, transaction_id: int):
    """
    Process the NGN disbursement for a confirmed off-ramp transaction.

    Retry logic: if Paystack is temporarily unavailable, the task will
    retry up to 3 times with 60-second intervals.  If all retries fail,
    the transaction is marked FAILED and logged for manual intervention.
    """
    db = SessionLocal()
    try:
        tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()

        if not tx:
            logger.error(f"Disbursement: tx #{transaction_id} not found")
            return

        if tx.status != TransactionStatus.CONFIRMED.value:
            logger.warning(
                f"Disbursement: tx #{tx.id} is not CONFIRMED "
                f"(status={tx.status}), skipping."
            )
            return

        logger.info(
            f"Processing disbursement for tx #{tx.id}: "
            f"₦{tx.ngn_amount:,.0f} → user #{tx.user_id}"
        )

        # Run the async disbursement logic in a sync Celery context
        loop = asyncio.new_event_loop()
        try:
            result = loop.run_until_complete(
                offramp_service.trigger_disbursement(db, tx.id)
            )
        finally:
            loop.close()

        if result and result.status == TransactionStatus.PAUSED.value:
            logger.warning(
                f"Tx #{tx.id} PAUSED due to slippage. Admin review required."
            )
        elif result and result.status == TransactionStatus.COMPLETED.value:
            logger.info(f"Tx #{tx.id} disbursement COMPLETED successfully.")
        elif result and result.status == TransactionStatus.FAILED.value:
            logger.error(f"Tx #{tx.id} disbursement FAILED.")

    except Exception as e:
        logger.error(f"Disbursement error for tx #{transaction_id}: {e}")
        # Retry the task
        raise self.retry(exc=e)
    finally:
        db.close()
