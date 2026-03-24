# LexPay Backend — Walkthrough

## Project Structure

```
backend/
├── main.py                  # FastAPI app, CORS, logging, routers
├── requirements.txt         # Python dependencies
├── .env                     # Environment config (SQLite dev)
├── .env.example             # Production template (PostgreSQL)
├── database/
│   ├── __init__.py
│   └── connection.py        # SQLAlchemy engine, session, get_db
├── models/
│   ├── __init__.py
│   ├── user.py              # User table
│   ├── wallet.py            # Wallet table
│   └── transaction.py       # Transaction table + enums
├── schemas/
│   ├── __init__.py
│   ├── user.py              # UserCreate, UserLogin, TokenResponse
│   ├── wallet.py            # Deposit/Convert/Withdraw/Send schemas
│   └── transaction.py       # TransactionResponse
├── services/
│   ├── __init__.py
│   ├── auth.py              # bcrypt + JWT + get_current_user
│   └── wallet.py            # All financial operations
├── routes/
│   ├── __init__.py
│   ├── auth.py              # POST /register, /login
│   ├── user.py              # GET /me
│   ├── wallet.py            # GET /wallet, POST deposit/convert/withdraw/send
│   └── transactions.py      # GET /transactions
└── tests/
    └── test_api.py          # 23 automated tests
```

## API Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/` | — | Health check |
| `POST` | `/api/auth/register` | — | Register + create wallet + JWT |
| `POST` | `/api/auth/login` | — | Login + JWT |
| `GET` | `/api/user/me` | ✓ | Get profile |
| `GET` | `/api/wallet` | ✓ | Get USDT & NGN balances |
| `POST` | `/api/wallet/deposit` | ✓ | Simulate USDT deposit |
| `POST` | `/api/wallet/convert` | ✓ | USDT → NGN (₦1,500 rate, 0.5% fee) |
| `POST` | `/api/wallet/withdraw` | ✓ | Withdraw NGN to bank (pending) |
| `POST` | `/api/wallet/send` | ✓ | Send USDT (TRC-20/ERC-20/BEP-20 fees) |
| `GET` | `/api/transactions` | ✓ | List transactions (optional `?type=` filter) |

## Test Results — 23/23 Passed ✓

```
tests/test_api.py::TestAuth::test_register                      PASSED
tests/test_api.py::TestAuth::test_register_duplicate_email       PASSED
tests/test_api.py::TestAuth::test_register_short_password        PASSED
tests/test_api.py::TestAuth::test_login                          PASSED
tests/test_api.py::TestAuth::test_login_wrong_password           PASSED
tests/test_api.py::TestAuth::test_login_nonexistent_user         PASSED
tests/test_api.py::TestUser::test_get_me                         PASSED
tests/test_api.py::TestUser::test_get_me_unauthorized            PASSED
tests/test_api.py::TestUser::test_get_me_bad_token               PASSED
tests/test_api.py::TestWallet::test_get_wallet                   PASSED
tests/test_api.py::TestWallet::test_deposit                      PASSED
tests/test_api.py::TestWallet::test_deposit_invalid_amount       PASSED
tests/test_api.py::TestWallet::test_convert                      PASSED
tests/test_api.py::TestWallet::test_convert_insufficient_balance PASSED
tests/test_api.py::TestWallet::test_withdraw                     PASSED
tests/test_api.py::TestWallet::test_withdraw_insufficient        PASSED
tests/test_api.py::TestWallet::test_send                         PASSED
tests/test_api.py::TestWallet::test_send_insufficient            PASSED
tests/test_api.py::TestTransactions::test_list_transactions      PASSED
tests/test_api.py::TestTransactions::test_filter_transactions    PASSED
tests/test_api.py::TestTransactions::test_empty_transactions     PASSED
tests/test_api.py::TestHealth::test_root                         PASSED
tests/test_api.py::TestHealth::test_api_health                   PASSED
```

## How to Run

```bash
cd backend
py -m pip install -r requirements.txt
py -m uvicorn main:app --reload
```

Then open **http://localhost:8000/docs** for the interactive Swagger UI.
