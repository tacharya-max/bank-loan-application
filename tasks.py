
import time

from celery_app import celery_app


@celery_app.task
def send_loan_notification(
    application_id: int,
    email: str,
    loan_type: str
):
    print(f"Sending loan notification to {email}")

    time.sleep(3)

    print("Loan notification sent successfully!")
    print(f"Application ID: {application_id}")
    print(f"Loan Type: {loan_type}")

    return {
        "status": "success",
        "application_id": application_id,
        "email": email
    }
