from __future__ import annotations
import os
import platform
from celery import Celery
from settings import settings

# Broker/result
BROKER = settings.REDIS_URL or "redis://localhost:6379/0"

# Export Celery instance as `celery` (primary)
celery = Celery(
    "tiny_matcher",
    broker=BROKER,
    backend=BROKER,
    include=["tasks"],  # ensures tasks.py is imported
)

celery.conf.update(
    task_routes={"tasks.*": {"queue": "default"}},
    broker_connection_retry_on_startup=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    timezone="UTC",
)

# Windows-safe default pool unless overridden by CLI
if platform.system() == "Windows":
    celery.conf.worker_pool = os.getenv("CELERY_WORKER_POOL", "solo")

# Optional alias for compatibility
app = celery
