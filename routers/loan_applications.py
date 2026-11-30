
import json
import logging

from fastapi import APIRouter, Body, Cookie, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from database import get_db
from models.loan_application import LoanApplication as LoanApplicationModel
from models.user import User
from schemas.common import APIResponse
from schemas.loan import LoanCreate, LoanResponse, LoanUpdate
from schemas.pagination import PaginatedData
from tasks import send_loan_notification
from utils.auth_dependency import get_current_user
from utils.pagination import pagination
from utils.redis_client import clear_user_loan_cache, redis_client

logger = logging.getLogger(__name__)
router = APIRouter()


# Common realistic loan response example
LOAN_EXAMPLE = {
    "application_id": 8,
    "user_id": 3,
    "loan_type": "Personal",
    "loan_amount": "500000.00",
    "loan_status": "Approved",
    "city": "Indore",
    "state": "Madhya Pradesh",
    "pincode": "452001"
}

LOAN_LIST_EXAMPLE = {
    "success": True,
    "message": "Loan applications fetched successfully",
    "data": {
        "total": 2,
        "page": 1,
        "limit": 10,
        "items": [
            LOAN_EXAMPLE,
            {
                "application_id": 9,
                "user_id": 3,
                "loan_type": "Home",
                "loan_amount": "1500000.00",
                "loan_status": "Pending",
                "city": "Indore",
                "state": "Madhya Pradesh",
                "pincode": "452001"
            }
        ]
    }
}


# 1. Search Loan Applications
@router.get(
    "/search",
    response_model=APIResponse[PaginatedData[LoanResponse]],
    summary="Search loan applications",
    description="Search loan applications by loan type. Applicants can search their own loans, while loan officers and admins can search applications.",
    responses={
        200: {
            "description": "Loan applications searched successfully",
            "content": {
                "application/json": {
                    "example": {
                        **LOAN_LIST_EXAMPLE,
                        "message": "Loan applications searched successfully"
                    }
                }
            }
        },
        401: {"description": "Authentication required"},
        403: {"description": "Permission denied"},
        422: {"description": "Invalid query parameters"}
    }
)
def search_loan_applications(
    loan_type: str | None = None,
    pagination_data: dict = Depends(pagination),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(LoanApplicationModel)

    if current_user.role == "applicant":
        query = query.filter(
            LoanApplicationModel.user_id == current_user.id
        )

    elif current_user.role not in ["loan_officer", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="You are not allowed to search loan applications"
        )

    if loan_type is not None:
        query = query.filter(
            LoanApplicationModel.loan_type == loan_type
        )

    total = query.count()

    loans = query.offset(
        pagination_data["skip"]
    ).limit(
        pagination_data["limit"]
    ).all()

    return {
        "success": True,
        "message": "Loan applications searched successfully",
        "data": {
            "total": total,
            "page": pagination_data["page"],
            "limit": pagination_data["limit"],
            "items": loans
        }
    }


# 2. Get User Profile
@router.get(
    "/profile",
    response_model=APIResponse[dict],
    summary="Get user profile",
    description="Returns the profile details of the currently authenticated user.",
    responses={
        200: {
            "description": "Profile fetched successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Profile fetched successfully",
                        "data": {
                            "id": 3,
                            "full_name": "Test User",
                            "email": "test@example.com",
                            "role": "applicant"
                        }
                    }
                }
            }
        },
        401: {"description": "Authentication required"}
    }
)
def get_profile(
    current_user: User = Depends(get_current_user)
):
    return {
        "success": True,
        "message": "Profile fetched successfully",
        "data": {
            "id": current_user.id,
            "full_name": current_user.full_name,
            "email": current_user.email,
            "role": current_user.role
        }
    }


# 3. Get Application Information
@router.get(
    "/info",
    response_model=APIResponse[dict],
    summary="Get application information",
    description="Returns basic information about the Bank Loan API.",
    responses={
        200: {
            "description": "Application information fetched successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Application information fetched successfully",
                        "data": {
                            "message": "Application information"
                        }
                    }
                }
            }
        }
    }
)
def get_info(response: Response):
    response.headers["X-App-Name"] = "Bank Loan API"

    return {
        "success": True,
        "message": "Application information fetched successfully",
        "data": {
            "message": "Application information"
        }
    }


# 4. Set Login Cookie (Demo)
@router.get(
    "/login",
    response_model=APIResponse[dict],
    summary="Set login cookie",
    description="Sets an HTTP-only user token cookie for demonstration.",
    responses={
        200: {
            "description": "Cookie set successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Login successful",
                        "data": {
                            "cookie_set": True
                        }
                    }
                }
            }
        }
    }
)
def login(response: Response):
    response.set_cookie(
        key="user_token",
        value="abc123",
        httponly=True,
        secure=False,
        samesite="lax"
    )

    return {
        "success": True,
        "message": "Login successful",
        "data": {
            "cookie_set": True
        }
    }


# 5. Check User Cookie
@router.get(
    "/check-cookie",
    response_model=APIResponse[dict],
    summary="Check user cookie",
    description="Reads and returns the user_token cookie.",
    responses={
        200: {
            "description": "Cookie checked successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Cookie checked successfully",
                        "data": {
                            "user_token": "abc123"
                        }
                    }
                }
            }
        }
    }
)
def check_cookie(user_token: str | None = Cookie(None)):
    return {
        "success": True,
        "message": "Cookie checked successfully",
        "data": {
            "user_token": user_token
        }
    }


# 6. Get All Loan Applications
@router.get(
    "/",
    response_model=APIResponse[PaginatedData[LoanResponse]],
    summary="Get loan applications",
    description="Returns the authenticated user's loan applications with standardized pagination. Results are cached in Redis.",
    responses={
        200: {
            "description": "Loan applications fetched successfully",
            "content": {
                "application/json": {
                    "example": LOAN_LIST_EXAMPLE
                }
            }
        },
        401: {"description": "Authentication required"},
        422: {"description": "Invalid pagination parameters"}
    }
)
def get_loan_applications(
    pagination_data: dict = Depends(pagination),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    cache_key = (
        f"loans:user:{current_user.id}:"
        f"page:{pagination_data['page']}:"
        f"limit:{pagination_data['limit']}"
    )

    cached_data = redis_client.get(cache_key)

    if cached_data:
        logger.info("CACHE HIT")
        response_data = json.loads(cached_data)

    else:
        logger.info("CACHE MISS")

        query = db.query(LoanApplicationModel).filter(
            LoanApplicationModel.user_id == current_user.id
        )

        total = query.count()

        loans = query.offset(
            pagination_data["skip"]
        ).limit(
            pagination_data["limit"]
        ).all()

        items = [
            LoanResponse.model_validate(loan).model_dump(mode="json")
            for loan in loans
        ]

        response_data = {
            "total": total,
            "page": pagination_data["page"],
            "limit": pagination_data["limit"],
            "items": items
        }

        redis_client.setex(
            cache_key,
            60,
            json.dumps(response_data)
        )

    return {
        "success": True,
        "message": "Loan applications fetched successfully",
        "data": response_data
    }


# 7. Get Single Loan Application
@router.get(
    "/{application_id}",
    response_model=APIResponse[LoanResponse],
    summary="Get single loan application",
    description="Returns a specific loan application belonging to the authenticated user.",
    responses={
        200: {
            "description": "Loan application fetched successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Loan application fetched successfully",
                        "data": LOAN_EXAMPLE
                    }
                }
            }
        },
        401: {"description": "Authentication required"},
        404: {"description": "Loan application not found"}
    }
)
def get_single_loan_application(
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
            detail="Loan application not found"
        )

    return {
        "success": True,
        "message": "Loan application fetched successfully",
        "data": loan
    }


# 8. Create Loan Application
@router.post(
    "/",
    response_model=APIResponse[LoanResponse],
    status_code=201,
    summary="Create a new loan application",
    description="Creates a loan application for the authenticated user, saves it with Pending status and sends a notification through Celery.",
    responses={
        201: {
            "description": "Loan application created successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Loan application created successfully",
                        "data": {
                            **LOAN_EXAMPLE,
                            "application_id": 13,
                            "loan_status": "Pending"
                        }
                    }
                }
            }
        },
        401: {"description": "Authentication required"},
        422: {"description": "Validation error"}
    }
)
def create_loan(
    loan: LoanCreate = Body(
        ...,
        openapi_examples={
            "personal_loan": {
                "summary": "Personal loan application",
                "value": {
                    "loan_type": "Personal",
                    "loan_amount": 500000,
                    "address": {
                        "city": "Indore",
                        "state": "Madhya Pradesh",
                        "pincode": "452001"
                    }
                }
            },
            "home_loan": {
                "summary": "Home loan application",
                "value": {
                    "loan_type": "Home",
                    "loan_amount": 1500000,
                    "address": {
                        "city": "Indore",
                        "state": "Madhya Pradesh",
                        "pincode": "452001"
                    }
                }
            }
        }
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    new_loan = LoanApplicationModel(
        user_id=current_user.id,
        loan_type=loan.loan_type,
        loan_amount=loan.loan_amount,
        loan_status="Pending",
        city=loan.address.city,
        state=loan.address.state,
        pincode=loan.address.pincode
    )

    db.add(new_loan)
    db.commit()
    clear_user_loan_cache(current_user.id)
    db.refresh(new_loan)

    send_loan_notification.delay(
        new_loan.application_id,
        current_user.email,
        new_loan.loan_type
    )

    return {
        "success": True,
        "message": "Loan application created successfully",
        "data": new_loan
    }


# 9. Replace Loan Application (PUT)
@router.put(
    "/{application_id}",
    response_model=APIResponse[LoanResponse],
    summary="Replace loan application",
    description="Replaces all editable loan application details for the authenticated user.",
    responses={
        200: {
            "description": "Loan application replaced successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Loan application replaced successfully",
                        "data": LOAN_EXAMPLE
                    }
                }
            }
        },
        401: {"description": "Authentication required"},
        404: {"description": "Loan application not found"},
        422: {"description": "Validation error"}
    }
)
def replace_loan(
    application_id: int,
    loan: LoanCreate = Body(
        ...,
        openapi_examples={
            "replace_loan": {
                "summary": "Replace loan details",
                "value": {
                    "loan_type": "Home",
                    "loan_amount": 1500000,
                    "address": {
                        "city": "Indore",
                        "state": "Madhya Pradesh",
                        "pincode": "452001"
                    }
                }
            }
        }
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    existing_loan = db.query(LoanApplicationModel).filter(
        LoanApplicationModel.application_id == application_id,
        LoanApplicationModel.user_id == current_user.id
    ).first()

    if existing_loan is None:
        raise HTTPException(
            status_code=404,
            detail="Loan application not found"
        )

    existing_loan.loan_type = loan.loan_type
    existing_loan.loan_amount = loan.loan_amount
    existing_loan.city = loan.address.city
    existing_loan.state = loan.address.state
    existing_loan.pincode = loan.address.pincode

    db.commit()
    clear_user_loan_cache(current_user.id)
    db.refresh(existing_loan)

    return {
        "success": True,
        "message": "Loan application replaced successfully",
        "data": existing_loan
    }


# 10. Partially Update Loan Application (PATCH)
@router.patch(
    "/{application_id}",
    response_model=APIResponse[LoanResponse],
    summary="Update loan application",
    description="Partially updates the specified loan application. Only supplied fields are modified.",
    responses={
        200: {
            "description": "Loan application updated successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "message": "Loan application updated successfully",
                        "data": LOAN_EXAMPLE
                    }
                }
            }
        },
        401: {"description": "Authentication required"},
        404: {"description": "Loan application not found"},
        422: {"description": "Validation error"}
    }
)
def update_loan_application(
    application_id: int,
    loan: LoanUpdate = Body(
        ...,
        openapi_examples={
            "update_amount": {
                "summary": "Update loan amount",
                "value": {
                    "loan_amount": 600000
                }
            },
            "update_address": {
                "summary": "Update address",
                "value": {
                    "address": {
                        "city": "Bhopal",
                        "state": "Madhya Pradesh",
                        "pincode": "462001"
                    }
                }
            }
        }
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    existing_loan = db.query(LoanApplicationModel).filter(
        LoanApplicationModel.application_id == application_id,
        LoanApplicationModel.user_id == current_user.id
    ).first()

    if existing_loan is None:
        raise HTTPException(
            status_code=404,
            detail="Loan application not found"
        )

    update_data = loan.model_dump(exclude_unset=True)

    if "address" in update_data:
        address = update_data.pop("address")

        if address is not None:
            existing_loan.city = address["city"]
            existing_loan.state = address["state"]
            existing_loan.pincode = address["pincode"]

    for field, value in update_data.items():
        if value is not None:
            setattr(existing_loan, field, value)

    db.commit()
    clear_user_loan_cache(current_user.id)
    db.refresh(existing_loan)

    return {
        "success": True,
        "message": "Loan application updated successfully",
        "data": existing_loan
    }


# 11. Delete Loan Application
@router.delete(
    "/{application_id}",
    status_code=204,
    summary="Delete loan application",
    description="Deletes the specified loan application belonging to the authenticated user. Returns HTTP 204 with no response body on success.",
    responses={
        204: {
            "description": "Loan application deleted successfully. No response body."
        },
        401: {"description": "Authentication required"},
        404: {"description": "Loan application not found"}
    }
)
def delete_loan(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    existing_loan = db.query(LoanApplicationModel).filter(
        LoanApplicationModel.application_id == application_id,
        LoanApplicationModel.user_id == current_user.id
    ).first()

    if existing_loan is None:
        raise HTTPException(
            status_code=404,
            detail="Loan application not found"
        )

    db.delete(existing_loan)
    db.commit()
    clear_user_loan_cache(current_user.id)

    return Response(status_code=204)
