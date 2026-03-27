"""
LexPay Off-Ramp API — Automated test suite.

Tests the new crypto-to-NGN off-ramp endpoints:
  - POST /api/quote       (rate lock)
  - POST /api/transaction/create  (create off-ramp tx)
  - POST /api/webhook/tatum       (deposit detection + double-spend)
  - GET  /api/transaction/{id}/status

External services (Tatum, Binance, CoinGecko, Paystack) are mocked
so tests run entirely offline with no API keys required.
"""

import sys
import os
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch, MagicMock

# Ensure backend/ is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Override DATABASE_URL before any imports
os.environ["DATABASE_URL"] = "sqlite:///./test_lexpay.db"
os.environ["SECRET_KEY"] = "test-secret-key"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.connection import Base, get_db
from main import app

# ── Test DB setup ────────────────────────────────────────────

TEST_DB_URL = "sqlite:///./test_lexpay.db"
test_engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_db():
    """Create fresh tables for every test."""
    import models  # noqa: F401
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


client = TestClient(app)


# ── Helpers ──────────────────────────────────────────────────

def register_and_get_token(email="offramp@example.com"):
    resp = client.post("/api/auth/register", json={
        "email": email,
        "password": "securepass123",
        "full_name": "Test User",
        "phone_number": "+234800000000",
    })
    assert resp.status_code == 201, f"Registration failed: {resp.text}"
    return resp.json()["access_token"]


def auth_header(token: str):
    return {"Authorization": f"Bearer {token}"}


# Mock the Binance rate fetch — returns a fixed rate of ₦1,580 per USDT
MOCK_RATE = 1580.0


async def mock_fetch_live_rate(asset: str) -> float:
    """Return a fixed rate for testing."""
    rates = {"USDT": 1580.0, "ETH": 5_200_000.0, "SOL": 237_000.0}
    return rates.get(asset, 1580.0)


async def mock_fetch_live_rate_slipped(asset: str) -> float:
    """Return a rate that has dropped >2% to trigger slippage guard."""
    return 1500.0  # ~5% below 1580


_addr_counter = 0

async def mock_generate_address(asset, network):
    global _addr_counter
    _addr_counter += 1
    return {"address": f"T_test_{asset}_{network}_addr{_addr_counter:06d}"}


async def mock_subscribe(address, network, webhook_url):
    return "sub_test_123"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# QUOTE TESTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class TestQuote:
    @patch("services.rate_service.fetch_live_rate", side_effect=mock_fetch_live_rate)
    def test_create_quote(self, mock_rate):
        """POST /api/quote returns a valid rate-lock object."""
        token = register_and_get_token("quote1@example.com")
        resp = client.post("/api/quote", json={
            "asset": "USDT",
            "amount": 100.0,
        }, headers=auth_header(token))

        assert resp.status_code == 201
        data = resp.json()
        assert data["asset"] == "USDT"
        assert data["amount"] == 100.0
        assert data["exchange_rate"] == 1580.0
        assert data["fee_percent"] == 0.015
        # Final rate = 1580 * (1 - 0.015) = 1556.3
        assert abs(data["final_rate"] - 1556.3) < 0.1
        # NGN amount = 100 * 1556.3 = 155,630
        assert abs(data["ngn_amount"] - 155630.0) < 1.0
        assert data["valid_for_seconds"] > 0
        assert data["quote_id"] > 0

    @patch("services.rate_service.fetch_live_rate", side_effect=mock_fetch_live_rate)
    def test_create_quote_eth(self, mock_rate):
        """POST /api/quote works for ETH."""
        token = register_and_get_token("quoteeth@example.com")
        resp = client.post("/api/quote", json={
            "asset": "ETH",
            "amount": 0.5,
        }, headers=auth_header(token))

        assert resp.status_code == 201
        data = resp.json()
        assert data["asset"] == "ETH"
        assert data["exchange_rate"] == 5_200_000.0

    def test_create_quote_invalid_asset(self):
        """POST /api/quote rejects unsupported assets."""
        token = register_and_get_token("quotebad@example.com")
        resp = client.post("/api/quote", json={
            "asset": "DOGE",
            "amount": 100.0,
        }, headers=auth_header(token))
        assert resp.status_code == 422

    def test_create_quote_unauthorized(self):
        """POST /api/quote requires authentication."""
        resp = client.post("/api/quote", json={
            "asset": "USDT",
            "amount": 100.0,
        })
        assert resp.status_code == 401


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TRANSACTION CREATE TESTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class TestTransactionCreate:
    @patch("services.tatum_service.subscribe_to_address", side_effect=mock_subscribe)
    @patch("services.tatum_service.generate_deposit_address", side_effect=mock_generate_address)
    @patch("services.rate_service.fetch_live_rate", side_effect=mock_fetch_live_rate)
    def test_create_transaction(self, mock_rate, mock_addr, mock_sub):
        """POST /api/transaction/create creates a pending off-ramp tx."""
        token = register_and_get_token("txcreate@example.com")

        # First create a quote
        quote_resp = client.post("/api/quote", json={
            "asset": "USDT",
            "amount": 100.0,
        }, headers=auth_header(token))
        quote_id = quote_resp.json()["quote_id"]

        # Create the transaction
        resp = client.post("/api/transaction/create", json={
            "quote_id": quote_id,
            "asset": "USDT",
            "amount": 100.0,
            "network": "tron",
            "bank_name": "GTBank",
            "bank_account_number": "0123456789",
            "bank_account_name": "Test User",
        }, headers=auth_header(token))

        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "awaiting_deposit"
        assert data["deposit_address"] is not None
        assert data["asset"] == "USDT"
        assert data["network"] == "tron"
        assert data["amount"] == 100.0
        assert data["ngn_amount"] > 0

    @patch("services.tatum_service.subscribe_to_address", side_effect=mock_subscribe)
    @patch("services.tatum_service.generate_deposit_address", side_effect=mock_generate_address)
    @patch("services.rate_service.fetch_live_rate", side_effect=mock_fetch_live_rate)
    def test_create_transaction_rejects_used_quote(self, mock_rate, mock_addr, mock_sub):
        """POST /api/transaction/create rejects an already-used quote."""
        token = register_and_get_token("txused@example.com")

        # Create a quote
        quote_resp = client.post("/api/quote", json={
            "asset": "USDT", "amount": 50.0,
        }, headers=auth_header(token))
        quote_id = quote_resp.json()["quote_id"]

        # Use it once
        client.post("/api/transaction/create", json={
            "quote_id": quote_id,
            "asset": "USDT", "amount": 50.0, "network": "tron",
            "bank_name": "GTBank", "bank_account_number": "0123456789",
            "bank_account_name": "Test User",
        }, headers=auth_header(token))

        # Try using the same quote again — should fail
        resp = client.post("/api/transaction/create", json={
            "quote_id": quote_id,
            "asset": "USDT", "amount": 50.0, "network": "tron",
            "bank_name": "GTBank", "bank_account_number": "0123456789",
            "bank_account_name": "Test User",
        }, headers=auth_header(token))

        assert resp.status_code == 400
        assert "already been used" in resp.json()["detail"]

    @patch("services.rate_service.fetch_live_rate", side_effect=mock_fetch_live_rate)
    def test_create_transaction_rejects_expired_quote(self, mock_rate):
        """POST /api/transaction/create rejects expired quotes."""
        token = register_and_get_token("txexpired@example.com")

        # Create a quote
        quote_resp = client.post("/api/quote", json={
            "asset": "USDT", "amount": 100.0,
        }, headers=auth_header(token))
        quote_id = quote_resp.json()["quote_id"]

        # Manually expire the quote in the DB
        db = TestSession()
        from models.rate_quote import RateQuote
        quote = db.query(RateQuote).filter(RateQuote.id == quote_id).first()
        quote.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()
        db.close()

        # Try using the expired quote
        resp = client.post("/api/transaction/create", json={
            "quote_id": quote_id,
            "asset": "USDT", "amount": 100.0, "network": "tron",
            "bank_name": "GTBank", "bank_account_number": "0123456789",
            "bank_account_name": "Test User",
        }, headers=auth_header(token))

        assert resp.status_code == 400
        assert "expired" in resp.json()["detail"]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# WEBHOOK & DOUBLE-SPEND TESTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class TestWebhookAndDoublespend:
    def _create_pending_tx(self, token, email_suffix="ds"):
        """Helper: create a quote + transaction to get a pending tx."""
        with patch("services.rate_service.fetch_live_rate", side_effect=mock_fetch_live_rate), \
             patch("services.tatum_service.generate_deposit_address", side_effect=mock_generate_address), \
             patch("services.tatum_service.subscribe_to_address", side_effect=mock_subscribe):

            quote_resp = client.post("/api/quote", json={
                "asset": "USDT", "amount": 100.0,
            }, headers=auth_header(token))
            quote_id = quote_resp.json()["quote_id"]

            tx_resp = client.post("/api/transaction/create", json={
                "quote_id": quote_id,
                "asset": "USDT", "amount": 100.0, "network": "tron",
                "bank_name": "GTBank", "bank_account_number": "0123456789",
                "bank_account_name": "Test User",
            }, headers=auth_header(token))

            return tx_resp.json()

    def test_tatum_webhook_records_deposit(self):
        """POST /api/webhook/tatum records the tx_hash and moves to CONFIRMING."""
        token = register_and_get_token("webhook1@example.com")
        tx_data = self._create_pending_tx(token)
        deposit_address = tx_data["deposit_address"]

        resp = client.post("/api/webhook/tatum", json={
            "txId": "0xabc123def456789",
            "address": deposit_address,
            "amount": 100.0,
        })

        assert resp.status_code == 200
        assert resp.json()["status"] == "received"

        # Verify status changed to CONFIRMING
        status_resp = client.get(
            f"/api/transaction/{tx_data['transaction_id']}/status",
            headers=auth_header(token),
        )
        assert status_resp.json()["status"] == "confirming"
        assert status_resp.json()["tx_hash"] == "0xabc123def456789"

    def test_double_spend_protection(self):
        """The same tx_hash cannot be processed twice (409 Conflict)."""
        token = register_and_get_token("double@example.com")
        tx_data = self._create_pending_tx(token)
        deposit_address = tx_data["deposit_address"]

        # First webhook — should succeed
        resp1 = client.post("/api/webhook/tatum", json={
            "txId": "0xdouble_spend_hash_123",
            "address": deposit_address,
            "amount": 100.0,
        })
        assert resp1.status_code == 200

        # Create another pending tx with a different address
        tx_data2 = self._create_pending_tx(
            register_and_get_token("double2@example.com")
        )

        # Second webhook with SAME tx_hash — should be rejected
        resp2 = client.post("/api/webhook/tatum", json={
            "txId": "0xdouble_spend_hash_123",
            "address": tx_data2["deposit_address"],
            "amount": 100.0,
        })
        assert resp2.status_code == 409
        assert "already been processed" in resp2.json()["detail"]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TRANSACTION STATUS TESTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class TestTransactionStatus:
    @patch("services.tatum_service.subscribe_to_address", side_effect=mock_subscribe)
    @patch("services.tatum_service.generate_deposit_address", side_effect=mock_generate_address)
    @patch("services.rate_service.fetch_live_rate", side_effect=mock_fetch_live_rate)
    def test_get_transaction_status(self, mock_rate, mock_addr, mock_sub):
        """GET /api/transaction/{id}/status returns full details."""
        token = register_and_get_token("status1@example.com")

        quote_resp = client.post("/api/quote", json={
            "asset": "USDT", "amount": 50.0,
        }, headers=auth_header(token))
        quote_id = quote_resp.json()["quote_id"]

        tx_resp = client.post("/api/transaction/create", json={
            "quote_id": quote_id,
            "asset": "USDT", "amount": 50.0, "network": "tron",
            "bank_name": "GTBank", "bank_account_number": "0123456789",
            "bank_account_name": "Test User",
        }, headers=auth_header(token))
        tx_id = tx_resp.json()["transaction_id"]

        resp = client.get(f"/api/transaction/{tx_id}/status", headers=auth_header(token))
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "awaiting_deposit"
        assert data["asset"] == "USDT"
        assert data["network"] == "tron"
        assert data["confirmations"] == 0
        assert data["required_confirmations"] == 3  # Tron default
        assert data["slippage_paused"] is False

    def test_get_nonexistent_transaction(self):
        """GET /api/transaction/99999/status returns 404."""
        token = register_and_get_token("statusbad@example.com")
        resp = client.get("/api/transaction/99999/status", headers=auth_header(token))
        assert resp.status_code == 404


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SLIPPAGE GUARD TESTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class TestSlippageGuard:
    def test_slippage_check_triggers_pause(self):
        """check_slippage() returns True when rate drifts >2%."""
        from services.rate_service import check_slippage
        import asyncio

        with patch("services.rate_service.fetch_live_rate", side_effect=mock_fetch_live_rate_slipped):
            # Locked at 1580, current is 1500 → ~5% drop → should trigger
            loop = asyncio.new_event_loop()
            result = loop.run_until_complete(check_slippage(1580.0, "USDT"))
            loop.close()
            assert result is True

    def test_slippage_check_passes(self):
        """check_slippage() returns False when rate is within tolerance."""
        from services.rate_service import check_slippage
        import asyncio

        with patch("services.rate_service.fetch_live_rate", side_effect=mock_fetch_live_rate):
            # Locked at 1580, current is 1580 → 0% drift → should pass
            loop = asyncio.new_event_loop()
            result = loop.run_until_complete(check_slippage(1580.0, "USDT"))
            loop.close()
            assert result is False
