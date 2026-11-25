from celery import Celery

from config import settings

celery_app = Celery(
    "bank_loan",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["tasks"]
)