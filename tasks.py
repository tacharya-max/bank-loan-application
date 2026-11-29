
import logging
import time

from celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task
def send_loan_notification(
    application_id: int,
    email: str,
    loan_type: str
):
    logger.info("Sending loan notification to %s", email)

    time.sleep(3)

    logger.info("Loan notification sent successfully!")
    logger.info("Application ID: %s", application_id)
    logger.info("Loan Type: %s", loan_type)

    return {
        "status": "success",
        "application_id": application_id,
        "email": email
    }
