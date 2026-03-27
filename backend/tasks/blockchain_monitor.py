"""
Blockchain monitor — Celery task that polls for transaction confirmations.

This worker runs on a 30-second schedule (configured in celery_app.py).
For each pending/confirming transaction, it:
  1. Calls the Tatum API to get the current confirmation count.
  2. Updates the transaction record with the new count.
  3. If confirmations >= required_confirmations, transitions the tx to
     CONFIRMED and queues the disbursement task.

WHY POLLING INSTEAD OF PURE WEBHOOKS?
  Tatum webhooks notify us when a deposit first appears, but they don't
  reliably fire for every new confirmation.  Polling ensures we don't
  miss the threshold crossing, even if a webhook is delayed or lost.
  The Celery worker is our safety net.

HOW THIS PREVENTS PREMATURE PAYOUTS:
  The payout (disbursement) task is only queued AFTER this worker confirms
  that the on-chain confirmation count meets the required threshold.
  Until that happens, the transaction stays in CONFIRMING status and no
  money is sent.  This protects against:
    • Network re-orgs (reversed transactions)
    • Race conditions from webhook replays
    • Attackers broadcasting unconfirmed fake transactions
"""

import logging
import asyncio

from celery_app import celery_app
from database.connection import SessionLocal
from models.transaction import Transaction, TransactionStatus
from services import tatum_service, offramp_service

logger = logging.getLogger("lexpay.blockchain_monitor")


@celery_app.task(name="tasks.blockchain_monitor.check_pending_transactions")
def check_pending_transactions():
    """
    Periodic task: scan all transactions in DETECTING or CONFIRMING status
    and update their confirmation counts from the blockchain.
    """
    db = SessionLocal()
    try:
        pending_txs = (
            db.query(Transaction)
            .filter(
                Transaction.status.in_([
                    TransactionStatus.CONFIRMING.value,
                    TransactionStatus.DETECTING.value,
                ])
            )
            .all()
        )

        if not pending_txs:
            return f"No pending transactions to check."

        logger.info(f"Checking {len(pending_txs)} pending transaction(s)...")

        for tx in pending_txs:
            try:
                _check_single_transaction(db, tx)
            except Exception as e:
                logger.error(f"Error checking tx #{tx.id}: {e}")
                continue

        return f"Checked {len(pending_txs)} transaction(s)."

    finally:
        db.close()


def _check_single_transaction(db, tx: Transaction):
    """
    Check a single transaction's confirmation status.

    Flow:
      1. Skip if no tx_hash recorded yet (deposit not detected).
      2. Query Tatum for the latest confirmation count.
      3. Update the transaction via offramp_service.
      4. If now CONFIRMED, queue the disbursement task.
    """
    if not tx.tx_hash:
        logger.debug(f"Tx #{tx.id}: no tx_hash yet, skipping.")
        return

    # Query Tatum for the current confirmation count.
    # Tatum normalises this across chains — we just read the
    # `confirmations` integer field from the response.
    loop = asyncio.new_event_loop()
    try:
        tx_detail = loop.run_until_complete(
            tatum_service.get_transaction_detail(tx.network, tx.tx_hash)
        )
    finally:
        loop.close()

    confirmations = tx_detail.get("confirmations", 0)

    # Update confirmation count in the database
    updated_tx = offramp_service.process_confirmation_update(
        db, tx.id, confirmations
    )

    # If the transaction just reached CONFIRMED status, queue the
    # disbursement task.  The disbursement worker will handle the
    # slippage check and Paystack payout.
    if updated_tx and updated_tx.status == TransactionStatus.CONFIRMED.value:
        from tasks.disbursement import process_disbursement
        process_disbursement.delay(tx.id)
        logger.info(f"Tx #{tx.id} confirmed — disbursement task queued.")


@celery_app.task(name="tasks.blockchain_monitor.monitor_single_transaction")
def monitor_single_transaction(transaction_id: int):
    """
    On-demand task: check a single transaction's confirmations.
    Useful when triggered immediately after a webhook notification.
    """
    db = SessionLocal()
    try:
        tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()
        if not tx:
            logger.warning(f"Transaction #{transaction_id} not found.")
            return

        _check_single_transaction(db, tx)
    finally:
        db.close()
