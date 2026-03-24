"""
Wallet & transaction service — all financial operations.
"""

import os
import uuid
from dotenv import load_dotenv
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from models.wallet import Wallet
from models.transaction import Transaction, TransactionType, TransactionStatus

load_dotenv()

CONVERSION_RATE = float(os.getenv("CONVERSION_RATE", "1500.0"))
CONVERSION_FEE_PERCENT = 0.005  # 0.5%

NETWORK_FEES = {
    "trc20": 1.0,
    "erc20": 5.0,
    "bep20": 0.5,
}


def generate_ref(prefix: str = "LP") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12].upper()}"


# ── Wallet CRUD ──────────────────────────────────────────────

def create_wallet(db: Session, user_id: int) -> Wallet:
    wallet = Wallet(user_id=user_id, usdt_balance=0.0, ngn_balance=0.0)
    db.add(wallet)
    db.commit()
    db.refresh(wallet)
    return wallet


def get_wallet(db: Session, user_id: int) -> Wallet:
    wallet = db.query(Wallet).filter(Wallet.user_id == user_id).first()
    if not wallet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wallet not found")
    return wallet


# ── Deposit (simulated) ─────────────────────────────────────

def deposit_usdt(db: Session, user_id: int, amount: float) -> Transaction:
    wallet = get_wallet(db, user_id)
    wallet.usdt_balance += amount

    tx = Transaction(
        user_id=user_id,
        type=TransactionType.DEPOSIT.value,
        crypto_amount=amount,
        ngn_amount=0.0,
        status=TransactionStatus.COMPLETED.value,
        description=f"USDT Deposit — {amount:.2f} USDT",
        reference=generate_ref("DEP"),
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx


# ── Conversion (USDT → NGN) ─────────────────────────────────

def convert_usdt_to_ngn(db: Session, user_id: int, amount: float) -> dict:
    wallet = get_wallet(db, user_id)

    if amount > wallet.usdt_balance:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient USDT balance. Available: {wallet.usdt_balance:.2f}",
        )

    fee = amount * CONVERSION_FEE_PERCENT
    net_amount = amount - fee
    ngn_amount = net_amount * CONVERSION_RATE

    wallet.usdt_balance -= amount
    wallet.ngn_balance += ngn_amount

    tx = Transaction(
        user_id=user_id,
        type=TransactionType.CONVERSION.value,
        crypto_amount=amount,
        ngn_amount=ngn_amount,
        status=TransactionStatus.COMPLETED.value,
        description=f"Converted {amount:.2f} USDT → ₦{ngn_amount:,.0f}",
        reference=generate_ref("CVT"),
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)

    return {
        "from_amount": amount,
        "to_amount": ngn_amount,
        "rate": CONVERSION_RATE,
        "fee": fee,
        "description": tx.description,
    }


# ── Withdrawal (NGN → bank) ─────────────────────────────────

def withdraw_ngn(
    db: Session,
    user_id: int,
    amount: float,
    bank_name: str,
    account_number: str,
    account_name: str,
) -> dict:
    wallet = get_wallet(db, user_id)

    if amount > wallet.ngn_balance:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient NGN balance. Available: ₦{wallet.ngn_balance:,.0f}",
        )

    wallet.ngn_balance -= amount
    ref = generate_ref("WTH")

    tx = Transaction(
        user_id=user_id,
        type=TransactionType.WITHDRAWAL.value,
        crypto_amount=0.0,
        ngn_amount=amount,
        status=TransactionStatus.PENDING.value,
        description=f"Withdrawal ₦{amount:,.0f} to {bank_name} ({account_name})",
        reference=ref,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)

    return {
        "reference": ref,
        "amount": amount,
        "status": tx.status,
        "bank_name": bank_name,
        "account_name": account_name,
        "description": tx.description,
    }


# ── Send crypto ──────────────────────────────────────────────

def send_crypto(
    db: Session,
    user_id: int,
    address: str,
    amount: float,
    network: str,
) -> dict:
    wallet = get_wallet(db, user_id)
    fee = NETWORK_FEES.get(network, 1.0)
    total = amount + fee

    if total > wallet.usdt_balance:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient USDT balance. Need {total:.2f} (including {fee} fee), available: {wallet.usdt_balance:.2f}",
        )

    wallet.usdt_balance -= total
    tx_hash = f"0x{uuid.uuid4().hex[:24]}"
    ref = generate_ref("SND")

    tx = Transaction(
        user_id=user_id,
        type=TransactionType.SEND.value,
        crypto_amount=amount,
        ngn_amount=0.0,
        status=TransactionStatus.COMPLETED.value,
        description=f"Sent {amount:.2f} USDT to {address[:8]}...{address[-6:]}",
        reference=ref,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)

    return {
        "tx_hash": tx_hash,
        "amount": amount,
        "fee": fee,
        "network": network,
        "status": tx.status,
        "description": tx.description,
    }


# ── Transactions ─────────────────────────────────────────────

def get_transactions(db: Session, user_id: int, tx_type: str | None = None) -> list[Transaction]:
    query = db.query(Transaction).filter(Transaction.user_id == user_id)
    if tx_type and tx_type != "all":
        query = query.filter(Transaction.type == tx_type)
    return query.order_by(Transaction.created_at.desc()).all()
