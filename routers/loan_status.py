
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models.loan_application import LoanApplication as LoanApplicationModel
from models.user import User
from schemas.loan import LoanResponse, LoanStatusUpdate
from schemas.common import APIResponse
from utils.auth_dependency import get_current_user
from utils.role_dependency import require_role

router = APIRouter()


@router.get(
    "/",
    response_model=APIResponse[list[dict]],
    summary="Get all loan statuses",
    description="Fetch the status of all loan applications belonging to the logged-in user.",
    responses={
        200: {
            "description": "Loan statuses fetched successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Loan statuses fetched successfully",
                        "data": [
                            {
                                "application_id": 1,
                                "loan_status": "Pending"
                            }
                        ]
                    }
                }
            }
        }
    }
)
def get_all_loan_statuses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    loans = db.query(LoanApplicationModel).filter(
        LoanApplicationModel.user_id == current_user.id
    ).all()

    result = []

    for loan in loans:
        result.append({
            "application_id": loan.application_id,
            "loan_status": loan.loan_status
        })

    return {
        "success": True,
        "message": "Loan statuses fetched successfully",
        "data": result
    }


@router.get(
    "/{application_id}",
    response_model=APIResponse[dict],
    summary="Get loan status by ID",
    description="Fetch the status of a specific loan application belonging to the logged-in user."
)
def get_loan_status(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    loan = db.query(LoanApplicationModel).filter(
        LoanApplicationModel.application_id == application_id,
        LoanApplicationModel.user_id == current_user.id
    ).first()

    if loan is None:
        raise HTTPException(
            status_code=404,
            detail="Loan status not found"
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
    "/{application_id}/status",
    response_model=APIResponse[LoanResponse],
    summary="Update loan application status",
    description="Allow loan officers and admins to update a loan application's status.",
    responses={
        200: {
            "description": "Loan status updated successfully"
        }
    }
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

    existing_loan.loan_status = update.loan_status

    db.commit()
    db.refresh(existing_loan)

    return {
        "success": True,
        "message": "Loan status updated successfully",
        "data": existing_loan
    }
