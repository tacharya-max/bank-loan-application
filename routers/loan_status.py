
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models.loan_application import LoanApplication as LoanApplicationModel
from models.user import User
from schemas.loan import (
    LoanResponse,
    LoanStatusUpdate,
    LoanAssignmentRequest,
)
from schemas.common import APIResponse
from utils.auth_dependency import get_current_user
from utils.role_dependency import require_role

router = APIRouter()


def get_loan_access_query(db: Session, current_user: User):
    query = db.query(LoanApplicationModel)

    if current_user.role == "applicant":
        query = query.filter(
            LoanApplicationModel.user_id == current_user.id
        )

    elif current_user.role == "loan_officer":
        query = query.filter(
            LoanApplicationModel.assigned_officer_id == current_user.id
        )

    elif current_user.role == "admin":
        pass

    else:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to access loan statuses"
        )

    return query


@router.get(
    "/",
    response_model=APIResponse[list[dict]],
    summary="Get all loan statuses",
    description="Fetch loan statuses based on the logged-in user's role."
)
def get_all_loan_statuses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    loans = get_loan_access_query(db, current_user).all()

    result = [
        {
            "application_id": loan.application_id,
            "loan_status": loan.loan_status
        }
        for loan in loans
    ]

    return {
        "success": True,
        "message": "Loan statuses fetched successfully",
        "data": result
    }


@router.get(
    "/{application_id}",
    response_model=APIResponse[dict],
    summary="Get loan status by ID"
)
def get_loan_status(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    loan = db.query(LoanApplicationModel).filter(
        LoanApplicationModel.application_id == application_id
    ).first()

    if loan is None:
        raise HTTPException(
            status_code=404,
            detail="Loan status not found"
        )

    if current_user.role == "applicant" and loan.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to access this loan"
        )

    if (
        current_user.role == "loan_officer"
        and loan.assigned_officer_id != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to access this loan"
        )

    if current_user.role not in ["applicant", "loan_officer", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to access loan statuses"
        )

    return {
        "success": True,
        "message": "Loan status fetched successfully",
        "data": {
            "application_id": loan.application_id,
            "loan_status": loan.loan_status
        }
    }


@router.patch(
    "/{application_id}/assign",
    response_model=APIResponse[LoanResponse],
    summary="Assign loan to an officer",
    description="Allow admins to assign a loan application to a loan officer."
)
def assign_loan_to_officer(
    application_id: int,
    assignment: LoanAssignmentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    loan = db.query(LoanApplicationModel).filter(
        LoanApplicationModel.application_id == application_id
    ).first()

    if loan is None:
        raise HTTPException(
            status_code=404,
            detail="Loan application not found"
        )

    officer = db.query(User).filter(
        User.id == assignment.officer_id
    ).first()

    if officer is None:
        raise HTTPException(
            status_code=404,
            detail="Loan officer not found"
        )

    if officer.role != "loan_officer":
        raise HTTPException(
            status_code=400,
            detail="Selected user is not a loan officer"
        )

    if not officer.is_active:
        raise HTTPException(
            status_code=400,
            detail="Loan officer account is inactive"
        )

    loan.assigned_officer_id = officer.id

    db.commit()
    db.refresh(loan)

    return {
        "success": True,
        "message": "Loan assigned successfully",
        "data": loan
    }


@router.patch(
    "/{application_id}/status",
    response_model=APIResponse[LoanResponse],
    summary="Update loan application status",
    description="Allow assigned loan officers or admins to update loan status."
)
def update_loan_status(
    application_id: int,
    update: LoanStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role("loan_officer", "admin")
    )
):
    existing_loan = db.query(LoanApplicationModel).filter(
        LoanApplicationModel.application_id == application_id
    ).first()

    if existing_loan is None:
        raise HTTPException(
            status_code=404,
            detail="Loan application not found"
        )

    if (
        current_user.role == "loan_officer"
        and existing_loan.assigned_officer_id != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to update this loan"
        )

    existing_loan.loan_status = update.loan_status

    db.commit()
    db.refresh(existing_loan)

    return {
        "success": True,
        "message": "Loan status updated successfully",
        "data": existing_loan
    }
