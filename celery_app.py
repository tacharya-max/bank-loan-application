
from celery import Celery

celery_app = Celery(
    "bank_loan",
    broker="redis://localhost:6379/1",
    backend="redis://localhost:6379/2",
    include=["tasks"]
)
