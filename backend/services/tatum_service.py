"""
Tatum service — blockchain wallet generation and transaction monitoring.

Tatum.io provides a unified REST API for interacting with multiple blockchains.
Key concepts:
  • HD Wallets / xpub: Tatum generates hierarchical-deterministic wallets.
    Each "generate address" call derives a new child key from your master
    extended public key (xpub), so every user gets a unique address but all
    funds flow into wallets you control.
  • Subscriptions: Tatum can call a webhook URL whenever an incoming
    transaction is detected on a watched address.
  • Transaction detail: Tatum normalises the response across chains — we
    read the `confirmations` field regardless of whether it's Tron, Ethereum,
    or Solana.
"""

import logging

import httpx
from fastapi import HTTPException, status

from config import get_settings

logger = logging.getLogger("lexpay.tatum_service")
settings = get_settings()

# ── Network → Tatum chain ID mapping ───────────────────────
TATUM_CHAIN_MAP = {
    "tron": "tron",
    "ethereum": "ethereum",
    "solana": "solana",
}


def _headers() -> dict:
    """Standard headers for Tatum API calls."""
    return {
        "x-api-key": settings.TATUM_API_KEY,
        "Content-Type": "application/json",
    }


async def generate_deposit_address(asset: str, network: str) -> dict:
    """
    Generate a fresh blockchain deposit address via Tatum.

    Under the hood, Tatum creates HD wallet addresses using your master xpub.
    Each call increments the derivation index, producing a unique address that
    you fully control.  No private keys are transferred — Tatum holds them in
    their KMS (Key Management System) or you manage them yourself.

    Returns:
        {"address": "T...", "derivation_index": 42, ...}
    """
    chain = TATUM_CHAIN_MAP.get(network.lower())
    if not chain:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported network: {network}",
        )

    # Tatum v3 endpoint: POST /v3/{chain}/account
    # This creates an account (wallet) and returns the deposit address.
    url = f"{settings.TATUM_API_URL}/{chain}/account"

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(url, headers=_headers(), json={})
            resp.raise_for_status()
            data = resp.json()
            logger.info(
                f"Tatum address generated: network={network}, "
                f"address={data.get('address', 'N/A')}"
            )
            return data
    except httpx.HTTPStatusError as e:
        logger.error(f"Tatum address generation failed: {e.response.text}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to generate deposit address. Please try again.",
        )
    except Exception as e:
        logger.error(f"Tatum address generation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Blockchain service unavailable.",
        )


async def get_transaction_detail(network: str, tx_hash: str) -> dict:
    """
    Fetch transaction details (including confirmation count) from Tatum.

    Tatum normalises the response across all supported chains.  The key field
    we care about is `confirmations` — an integer that increases as the
    network mines/validates new blocks on top of the one containing our tx.

    Returns:
        {"confirmations": 5, "amount": "100.0", "status": "confirmed", ...}
    """
    chain = TATUM_CHAIN_MAP.get(network.lower(), network)
    url = f"{settings.TATUM_API_URL}/{chain}/transaction/{tx_hash}"

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(url, headers=_headers())
            resp.raise_for_status()
            return resp.json()
    except httpx.HTTPStatusError as e:
        logger.error(f"Tatum tx detail failed: {e.response.text}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to fetch transaction details.",
        )
    except Exception as e:
        logger.error(f"Tatum tx detail error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Blockchain service unavailable.",
        )


async def subscribe_to_address(
    address: str, network: str, webhook_url: str
) -> str:
    """
    Create a Tatum webhook subscription for incoming transactions on `address`.

    When Tatum detects a new incoming transfer, it will POST a JSON payload to
    `webhook_url` containing the tx hash, amount, and other details.  This
    triggers our confirmation monitoring pipeline.

    Returns:
        The Tatum subscription ID (used to manage/cancel the subscription).
    """
    chain = TATUM_CHAIN_MAP.get(network.lower(), network)

    payload = {
        "type": "ADDRESS_TRANSACTION",
        "attr": {
            "address": address,
            "chain": chain.upper(),
            "url": webhook_url,
        },
    }

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"{settings.TATUM_API_URL}/subscription",
                headers=_headers(),
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            subscription_id = data.get("id", "")
            logger.info(
                f"Tatum subscription created: address={address}, "
                f"sub_id={subscription_id}"
            )
            return subscription_id
    except Exception as e:
        logger.error(f"Tatum subscription error: {e}")
        # Non-fatal — we can still poll for transactions without webhooks
        return ""
