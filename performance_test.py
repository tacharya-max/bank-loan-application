
from sqlalchemy import event
from sqlalchemy.orm import joinedload

from database import engine, SessionLocal
from models.loan_application import LoanApplication
from models.user import User


query_count = 0


def count_queries(
    conn,
    cursor,
    statement,
    parameters,
    context,
    executemany
):
    global query_count
    query_count += 1


event.listen(engine, "before_cursor_execute", count_queries)

db = SessionLocal()

try:
    query_count = 0

    loans = (
        db.query(LoanApplication)
        .options(
            joinedload(LoanApplication.user),
            joinedload(LoanApplication.assigned_officer)
        )
        .all()
    )

    for loan in loans:
        print("Application ID:", loan.application_id)
        print("Applicant:", loan.user.full_name)

        if loan.assigned_officer:
            print("Officer:", loan.assigned_officer.full_name)

    print("\nTotal SQL Queries:", query_count)

finally:
    db.close()
    event.remove(engine, "before_cursor_execute", count_queries)
