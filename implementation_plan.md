# LexPay FastAPI Backend

Build a complete FastAPI backend for LexPay — a crypto-to-Naira conversion platform. The backend goes in `backend/` within the existing project directory.

## Proposed Changes

### Project Setup

#### [NEW] [requirements.txt](file:///c:/Users/USER/Documents/lexpayy/backend/requirements.txt)
Dependencies: `fastapi`, `uvicorn`, `sqlalchemy`, `psycopg2-binary`, `python-jose[cryptography]`, `passlib[bcrypt]`, `pydantic[email]`, `python-dotenv`, `alembic`

#### [NEW] [.env.example](file:///c:/Users/USER/Documents/lexpayy/backend/.env.example)
Template for env vars: `DATABASE_URL`, `SECRET_KEY`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`

#### [NEW] [main.py](file:///c:/Users/USER/Documents/lexpayy/backend/main.py)
FastAPI app entrypoint. Registers all routers, CORS middleware, startup event to create tables, logging config.

---

### Database Layer

#### [NEW] [database/connection.py](file:///c:/Users/USER/Documents/lexpayy/backend/database/connection.py)
SQLAlchemy engine, `SessionLocal`, `Base`, and `get_db` dependency.

#### [NEW] [database/\_\_init\_\_.py](file:///c:/Users/USER/Documents/lexpayy/backend/database/__init__.py)

---

### Models (SQLAlchemy)

#### [NEW] [models/user.py](file:///c:/Users/USER/Documents/lexpayy/backend/models/user.py)
[User](file:///c:/Users/USER/Documents/lexpayy/services/api.ts#6-13) table: `id`, `email` (unique), `password` (hashed), `phone_number`, `full_name`, `created_at`

#### [NEW] [models/wallet.py](file:///c:/Users/USER/Documents/lexpayy/backend/models/wallet.py)
[Wallet](file:///c:/Users/USER/Documents/lexpayy/app/send.tsx#38-44) table: `id`, `user_id` (FK → users), `usdt_balance` (default 0), `ngn_balance` (default 0)

#### [NEW] [models/transaction.py](file:///c:/Users/USER/Documents/lexpayy/backend/models/transaction.py)
[Transaction](file:///c:/Users/USER/Documents/lexpayy/services/api.ts#19-29) table: `id`, `user_id` (FK → users), `type` (deposit/conversion/withdrawal/send), `crypto_amount`, `ngn_amount`, `status` (pending/completed/failed), `description`, `reference`, `created_at`

#### [NEW] [models/\_\_init\_\_.py](file:///c:/Users/USER/Documents/lexpayy/backend/models/__init__.py)

---

### Schemas (Pydantic)

#### [NEW] [schemas/user.py](file:///c:/Users/USER/Documents/lexpayy/backend/schemas/user.py)
`UserCreate`, `UserLogin`, `UserResponse`, `TokenResponse`

#### [NEW] [schemas/wallet.py](file:///c:/Users/USER/Documents/lexpayy/backend/schemas/wallet.py)
`WalletResponse`, `DepositRequest`, `ConvertRequest`, `WithdrawRequest`, `SendRequest`, `ConversionResponse`, `WithdrawResponse`, `SendResponse`

#### [NEW] [schemas/transaction.py](file:///c:/Users/USER/Documents/lexpayy/backend/schemas/transaction.py)
`TransactionResponse`, `TransactionListResponse`

#### [NEW] [schemas/\_\_init\_\_.py](file:///c:/Users/USER/Documents/lexpayy/backend/schemas/__init__.py)

---

### Services (Business Logic)

#### [NEW] [services/auth.py](file:///c:/Users/USER/Documents/lexpayy/backend/services/auth.py)
`hash_password()`, `verify_password()`, `create_access_token()`, `get_current_user()` dependency

#### [NEW] [services/wallet.py](file:///c:/Users/USER/Documents/lexpayy/backend/services/wallet.py)
`create_wallet()`, `get_wallet()`, `deposit_usdt()`, `convert_usdt_to_ngn()`, `withdraw_ngn()`, `send_crypto()`
- Conversion rate: 1 USDT = 1500 NGN
- Conversion fee: 0.5%
- Network fees by type for send

#### [NEW] [services/\_\_init\_\_.py](file:///c:/Users/USER/Documents/lexpayy/backend/services/__init__.py)

---

### Routes

#### [NEW] [routes/auth.py](file:///c:/Users/USER/Documents/lexpayy/backend/routes/auth.py)
- `POST /api/auth/register` — register user, create wallet, return token
- `POST /api/auth/login` — validate credentials, return token

#### [NEW] [routes/user.py](file:///c:/Users/USER/Documents/lexpayy/backend/routes/user.py)
- `GET /api/user/me` — return current user info (JWT protected)

#### [NEW] [routes/wallet.py](file:///c:/Users/USER/Documents/lexpayy/backend/routes/wallet.py)
- `GET /api/wallet` — return wallet balances
- `POST /api/wallet/deposit` — simulate USDT deposit
- `POST /api/wallet/convert` — convert USDT → NGN
- `POST /api/wallet/withdraw` — request NGN withdrawal
- `POST /api/wallet/send` — send USDT to external address

#### [NEW] [routes/transactions.py](file:///c:/Users/USER/Documents/lexpayy/backend/routes/transactions.py)
- `GET /api/transactions` — list transactions with optional `type` filter

#### [NEW] [routes/\_\_init\_\_.py](file:///c:/Users/USER/Documents/lexpayy/backend/routes/__init__.py)

---

### Testing

#### [NEW] [tests/test_api.py](file:///c:/Users/USER/Documents/lexpayy/backend/tests/test_api.py)
Automated tests using FastAPI's `TestClient` with an in-memory SQLite database:
- Auth: register, login, duplicate email rejection
- User: get profile
- Wallet: get balance, deposit, convert, withdraw, send
- Transactions: list, filter by type
- Error cases: insufficient balance, invalid amounts

## Verification Plan

### Automated Tests
Run the test suite (uses SQLite in-memory, no PostgreSQL needed):
```
cd c:\Users\USER\Documents\lexpayy\backend
pip install -r requirements.txt
pip install pytest httpx
python -m pytest tests/test_api.py -v
```

### Manual Verification
Start the dev server and open the Swagger docs:
```
cd c:\Users\USER\Documents\lexpayy\backend
uvicorn main:app --reload
```
Then open `http://localhost:8000/docs` — the interactive Swagger UI lets you test every endpoint.
