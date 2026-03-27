"""
LexPay Backend — FastAPI Application
Crypto-to-Naira conversion platform.
"""

import logging
import sys

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from database.connection import engine, Base
from routes import auth, user, wallet, transactions, quote, offramp

# ── Logging ──────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-8s │ %(name)s │ %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("lexpay")


# ── App ──────────────────────────────────────────────────────

app = FastAPI(
    title="LexPay API",
    description="Crypto-to-Naira conversion platform — MVP Backend",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — allow the React Native app and web clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Global error handler ────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred. Please try again later."},
    )


# ── Create tables on startup ────────────────────────────────

@app.on_event("startup")
def on_startup():
    logger.info("Creating database tables...")
    # Import all models so Base knows about them
    import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    logger.info("LexPay API ready ✓")


# ── Register routers ────────────────────────────────────────

app.include_router(auth.router)
app.include_router(user.router)
app.include_router(wallet.router)
app.include_router(transactions.router)
app.include_router(quote.router)
app.include_router(offramp.router)


# ── Health check ─────────────────────────────────────────────

@app.get("/", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "app": "LexPay API",
        "version": "1.0.0",
    }


@app.get("/api/health", tags=["Health"])
def api_health():
    return {"status": "ok", "message": "LexPay API is running"}
