"""
LexPay — Centralized configuration.

All API keys, thresholds, and connection strings are loaded from environment
variables so nothing secret is ever hardcoded.
"""

import os
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Application-wide settings populated from environment variables."""

    # ── Database ────────────────────────────────────────────
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./lexpay.db")

    # ── Auth / JWT ──────────────────────────────────────────
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-key")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

    # ── Tatum.io (Blockchain API) ───────────────────────────
    # Tatum provides unified REST endpoints for generating wallets,
    # monitoring addresses, and querying transaction confirmations
    # across Tron, Ethereum, and Solana.
    TATUM_API_KEY: str = os.getenv("TATUM_API_KEY", "")
    TATUM_API_URL: str = os.getenv("TATUM_API_URL", "https://api.tatum.io/v3")

    # ── Paystack (Fiat Payout API) ──────────────────────────
    # Paystack handles NGN bank transfers (disbursements).
    # The secret key authorises server-to-server calls.
    PAYSTACK_SECRET_KEY: str = os.getenv("PAYSTACK_SECRET_KEY", "")
    PAYSTACK_API_URL: str = os.getenv("PAYSTACK_API_URL", "https://api.paystack.co")

    # ── Celery / Redis ──────────────────────────────────────
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # ── Exchange-rate settings ──────────────────────────────
    CONVERSION_FEE_PERCENT: float = float(os.getenv("CONVERSION_FEE_PERCENT", "0.015"))  # 1.5%
    RATE_LOCK_TTL_MINUTES: int = int(os.getenv("RATE_LOCK_TTL_MINUTES", "10"))
    SLIPPAGE_THRESHOLD_PERCENT: float = float(os.getenv("SLIPPAGE_THRESHOLD_PERCENT", "0.02"))  # 2%

    # ── Blockchain confirmation thresholds ───────────────────
    # These define how many on-chain confirmations are required
    # before a deposit is considered final (safe from re-orgs).
    TRON_CONFIRMATIONS: int = int(os.getenv("TRON_CONFIRMATIONS", "3"))
    ETH_CONFIRMATIONS: int = int(os.getenv("ETH_CONFIRMATIONS", "12"))
    SOL_CONFIRMATIONS: int = int(os.getenv("SOL_CONFIRMATIONS", "1"))

    # ── Webhook base URL (for Tatum subscriptions) ──────────
    WEBHOOK_BASE_URL: str = os.getenv("WEBHOOK_BASE_URL", "http://localhost:8000")

    def get_required_confirmations(self, network: str) -> int:
        """Return the confirmation threshold for a given network."""
        mapping = {
            "tron": self.TRON_CONFIRMATIONS,
            "ethereum": self.ETH_CONFIRMATIONS,
            "solana": self.SOL_CONFIRMATIONS,
        }
        return mapping.get(network.lower(), 3)


@lru_cache()
def get_settings() -> Settings:
    """Singleton accessor — cached after first call."""
    return Settings()
