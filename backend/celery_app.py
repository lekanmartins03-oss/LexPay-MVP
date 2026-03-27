"""
Celery application — background task processing.

Uses Redis as both message broker and result backend.
Start the worker with:
    celery -A celery_app worker --loglevel=info --beat

The --beat flag enables the periodic task scheduler (used for polling
blockchain confirmations every 30 seconds).
"""

from celery import Celery
from celery.schedules import timedelta
from config import get_settings

settings = get_settings()

celery_app = Celery(
    "lexpay",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["tasks.blockchain_monitor", "tasks.disbursement"],
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Periodic tasks (Celery Beat)
    beat_schedule={
        # Poll all pending/confirming transactions every 30 seconds
        "check-blockchain-confirmations": {
            "task": "tasks.blockchain_monitor.check_pending_transactions",
            "schedule": timedelta(seconds=30),
        },
    },
)
