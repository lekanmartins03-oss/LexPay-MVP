"""
LexPay API — Automated test suite.
Uses SQLite in-memory database (no PostgreSQL needed).
"""

import sys
import os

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


# Override globally before creating the client
app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_db():
    """Create fresh tables for every test."""
    # Import models so Base knows about them
    import models  # noqa: F401
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


client = TestClient(app)


# ── Helper ───────────────────────────────────────────────────

def register_and_get_token(
    email="test@example.com",
    password="securepass123",
    full_name="Test User",
):
    resp = client.post("/api/auth/register", json={
        "email": email,
        "password": password,
        "full_name": full_name,
        "phone_number": "+234800000000",
    })
    assert resp.status_code == 201, f"Registration failed: {resp.text}"
    return resp.json()["access_token"]


def auth_header(token: str):
    return {"Authorization": f"Bearer {token}"}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AUTH TESTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class TestAuth:
    def test_register(self):
        resp = client.post("/api/auth/register", json={
            "email": "john@example.com",
            "password": "password123",
            "full_name": "John Doe",
            "phone_number": "+234801234567",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert "access_token" in data
        assert data["user"]["email"] == "john@example.com"
        assert data["user"]["full_name"] == "John Doe"

    def test_register_duplicate_email(self):
        register_and_get_token("dup@example.com")
        resp = client.post("/api/auth/register", json={
            "email": "dup@example.com",
            "password": "password123",
        })
        assert resp.status_code == 409

    def test_register_short_password(self):
        resp = client.post("/api/auth/register", json={
            "email": "short@example.com",
            "password": "123",
        })
        assert resp.status_code == 422  # Validation error

    def test_login(self):
        register_and_get_token("login@example.com", "mypassword")
        resp = client.post("/api/auth/login", json={
            "email": "login@example.com",
            "password": "mypassword",
        })
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    def test_login_wrong_password(self):
        register_and_get_token("wrong@example.com", "correctpass")
        resp = client.post("/api/auth/login", json={
            "email": "wrong@example.com",
            "password": "wrongpass",
        })
        assert resp.status_code == 401

    def test_login_nonexistent_user(self):
        resp = client.post("/api/auth/login", json={
            "email": "nobody@example.com",
            "password": "password",
        })
        assert resp.status_code == 401


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# USER TESTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class TestUser:
    def test_get_me(self):
        token = register_and_get_token("me@example.com")
        resp = client.get("/api/user/me", headers=auth_header(token))
        assert resp.status_code == 200
        assert resp.json()["email"] == "me@example.com"

    def test_get_me_unauthorized(self):
        resp = client.get("/api/user/me")
        assert resp.status_code == 401

    def test_get_me_bad_token(self):
        resp = client.get("/api/user/me", headers=auth_header("invalid.token.here"))
        assert resp.status_code == 401


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# WALLET TESTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class TestWallet:
    def test_get_wallet(self):
        token = register_and_get_token("wallet@example.com")
        resp = client.get("/api/wallet", headers=auth_header(token))
        assert resp.status_code == 200
        data = resp.json()
        assert data["usdt_balance"] == 0.0
        assert data["ngn_balance"] == 0.0

    def test_deposit(self):
        token = register_and_get_token("deposit@example.com")
        resp = client.post("/api/wallet/deposit", json={"amount": 500.0}, headers=auth_header(token))
        assert resp.status_code == 201
        assert resp.json()["usdt_balance"] == 500.0

    def test_deposit_invalid_amount(self):
        token = register_and_get_token("depinv@example.com")
        resp = client.post("/api/wallet/deposit", json={"amount": -10}, headers=auth_header(token))
        assert resp.status_code == 422

    def test_convert(self):
        token = register_and_get_token("convert@example.com")
        # Deposit first
        client.post("/api/wallet/deposit", json={"amount": 100.0}, headers=auth_header(token))
        # Convert
        resp = client.post("/api/wallet/convert", json={"amount": 50.0}, headers=auth_header(token))
        assert resp.status_code == 200
        data = resp.json()
        assert data["rate"] == 1500.0
        assert data["from_amount"] == 50.0
        assert data["fee"] == 50.0 * 0.005  # 0.5% fee
        expected_ngn = (50.0 - data["fee"]) * 1500.0
        assert abs(data["to_amount"] - expected_ngn) < 0.01

    def test_convert_insufficient_balance(self):
        token = register_and_get_token("convlow@example.com")
        resp = client.post("/api/wallet/convert", json={"amount": 100.0}, headers=auth_header(token))
        assert resp.status_code == 400

    def test_withdraw(self):
        token = register_and_get_token("withdraw@example.com")
        # Deposit + convert to get NGN
        client.post("/api/wallet/deposit", json={"amount": 200.0}, headers=auth_header(token))
        client.post("/api/wallet/convert", json={"amount": 200.0}, headers=auth_header(token))
        # Withdraw
        resp = client.post("/api/wallet/withdraw", json={
            "amount": 50000,
            "bank_name": "GTBank",
            "account_number": "0123456789",
            "account_name": "Test User",
        }, headers=auth_header(token))
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "pending"
        assert "reference" in data

    def test_withdraw_insufficient(self):
        token = register_and_get_token("wdlow@example.com")
        resp = client.post("/api/wallet/withdraw", json={
            "amount": 50000,
            "bank_name": "GTBank",
            "account_number": "0123456789",
            "account_name": "Test User",
        }, headers=auth_header(token))
        assert resp.status_code == 400

    def test_send(self):
        token = register_and_get_token("send@example.com")
        client.post("/api/wallet/deposit", json={"amount": 100.0}, headers=auth_header(token))
        resp = client.post("/api/wallet/send", json={
            "address": "TXqH5oKbCRe8mfP9wjLCWNBeDxPgEn4KZh",
            "amount": 10.0,
            "network": "trc20",
        }, headers=auth_header(token))
        assert resp.status_code == 200
        data = resp.json()
        assert data["amount"] == 10.0
        assert data["fee"] == 1.0  # TRC-20 fee
        assert "tx_hash" in data
        # Verify balance deducted (10 + 1 fee = 11)
        w = client.get("/api/wallet", headers=auth_header(token))
        assert w.json()["usdt_balance"] == 89.0

    def test_send_insufficient(self):
        token = register_and_get_token("sendlow@example.com")
        resp = client.post("/api/wallet/send", json={
            "address": "TXqH5oKbCRe8mfP9wjLCWNBeDxPgEn4KZh",
            "amount": 100.0,
            "network": "trc20",
        }, headers=auth_header(token))
        assert resp.status_code == 400


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TRANSACTION TESTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class TestTransactions:
    def test_list_transactions(self):
        token = register_and_get_token("txlist@example.com")
        client.post("/api/wallet/deposit", json={"amount": 500.0}, headers=auth_header(token))
        client.post("/api/wallet/convert", json={"amount": 100.0}, headers=auth_header(token))
        resp = client.get("/api/transactions", headers=auth_header(token))
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2

    def test_filter_transactions(self):
        token = register_and_get_token("txfilter@example.com")
        client.post("/api/wallet/deposit", json={"amount": 500.0}, headers=auth_header(token))
        client.post("/api/wallet/convert", json={"amount": 100.0}, headers=auth_header(token))
        # Filter deposit only
        resp = client.get("/api/transactions?type=deposit", headers=auth_header(token))
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["type"] == "deposit"

    def test_empty_transactions(self):
        token = register_and_get_token("txempty@example.com")
        resp = client.get("/api/transactions", headers=auth_header(token))
        assert resp.status_code == 200
        assert resp.json() == []


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HEALTH TESTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class TestHealth:
    def test_root(self):
        resp = client.get("/")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_api_health(self):
        resp = client.get("/api/health")
        assert resp.status_code == 200
