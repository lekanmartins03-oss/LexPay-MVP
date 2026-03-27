"""
Paystack service — handles NGN bank payouts (transfers).

Flow:
  1. create_transfer_recipient() — register the user's bank account with
     Paystack and receive a `recipient_code`.
  2. initiate_transfer() — send NGN from your Paystack balance to the
     recipient's bank account.
  3. verify_transfer() — check the transfer status (useful for retries).

All amounts are in **kobo** (1 NGN = 100 kobo) as required by the Paystack API.
"""

import logging

import httpx
from fastapi import HTTPException, status

from config import get_settings

logger = logging.getLogger("lexpay.paystack_service")
settings = get_settings()


def _headers() -> dict:
    """Standard headers for Paystack API calls."""
    return {
        "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}",
        "Content-Type": "application/json",
    }


async def create_transfer_recipient(
    bank_code: str,
    account_number: str,
    account_name: str,
) -> str:
    """
    Register a bank account as a Paystack Transfer Recipient.

    Paystack requires you to create a recipient before initiating a transfer.
    The `recipient_code` returned is reusable for future payouts to the same
    account.

    Args:
        bank_code: Paystack bank code (e.g. "058" for GTBank).
        account_number: 10-digit NUBAN account number.
        account_name: Account holder's name.

    Returns:
        The Paystack `recipient_code` string.
    """
    payload = {
        "type": "nuban",
        "name": account_name,
        "account_number": account_number,
        "bank_code": bank_code,
        "currency": "NGN",
    }

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"{settings.PAYSTACK_API_URL}/transferrecipient",
                headers=_headers(),
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()

            if not data.get("status"):
                raise ValueError(data.get("message", "Unknown Paystack error"))

            recipient_code = data["data"]["recipient_code"]
            logger.info(f"Paystack recipient created: {recipient_code}")
            return recipient_code

    except httpx.HTTPStatusError as e:
        logger.error(f"Paystack recipient creation failed: {e.response.text}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to register bank account for payout.",
        )
    except Exception as e:
        logger.error(f"Paystack recipient error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Payment service unavailable.",
        )


async def initiate_transfer(
    amount_kobo: int,
    recipient_code: str,
    reference: str,
) -> dict:
    """
    Initiate a bank transfer via Paystack.

    This moves NGN from your Paystack balance to the recipient's bank account.
    The transfer is asynchronous — Paystack queues it and processes within
    minutes (sometimes seconds).

    Args:
        amount_kobo: Amount in kobo (₦1 = 100 kobo).  E.g. ₦50,000 = 5_000_000.
        recipient_code: The recipient_code from create_transfer_recipient().
        reference: A unique reference for idempotency.

    Returns:
        {"transfer_code": "TRF_xxx", "status": "pending", ...}
    """
    payload = {
        "source": "balance",
        "amount": amount_kobo,
        "recipient": recipient_code,
        "reference": reference,
        "reason": "LexPay crypto-to-NGN payout",
    }

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"{settings.PAYSTACK_API_URL}/transfer",
                headers=_headers(),
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()

            if not data.get("status"):
                raise ValueError(data.get("message", "Transfer failed"))

            transfer_data = data["data"]
            logger.info(
                f"Paystack transfer initiated: code={transfer_data.get('transfer_code')}, "
                f"amount={amount_kobo} kobo, ref={reference}"
            )
            return {
                "transfer_code": transfer_data.get("transfer_code", ""),
                "status": transfer_data.get("status", "pending"),
                "reference": reference,
            }

    except httpx.HTTPStatusError as e:
        logger.error(f"Paystack transfer failed: {e.response.text}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to initiate bank transfer.",
        )
    except Exception as e:
        logger.error(f"Paystack transfer error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Payment service unavailable.",
        )


async def verify_transfer(reference: str) -> dict:
    """
    Verify the status of a Paystack transfer.

    Returns:
        {"status": "success" | "pending" | "failed", ...}
    """
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"{settings.PAYSTACK_API_URL}/transfer/verify/{reference}",
                headers=_headers(),
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("data", {})
    except Exception as e:
        logger.error(f"Paystack verify error: {e}")
        return {"status": "unknown", "error": str(e)}
