
import logging
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from database import get_db
from models.user import User
from schemas.auth_schema import (
    LogoutRequest,
    RefreshTokenRequest,
    TokenResponse,
    UserResponse,
    UserSignup,
)
from schemas.common import APIResponse
from utils.auth_dependency import get_current_user, oauth2_scheme
from utils.redis_client import (
    blacklist_token,
    check_token_bucket,
    is_token_blacklisted,
)
from utils.security import hash_password, verify_password
from utils.token import (
    create_access_token,
    create_refresh_token,
    verify_access_token,
    verify_refresh_token,
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/signup",
    response_model=APIResponse[UserResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Create a new user account with validated user details."
)
def signup(
    user_data: UserSignup,
    db: Session = Depends(get_db)
):
    existing_user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    new_user = User(
        full_name=user_data.full_name,
        email=user_data.email,
        phone=user_data.phone,
        hashed_password=hash_password(user_data.password)
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "success": True,
        "message": "User registered successfully",
        "data": new_user
    }


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login user",
    description="Authenticate user credentials and generate access and refresh tokens."
)
def login(
    request: Request,
    login_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    client_ip = request.client.host if request.client else "unknown"

    logger.debug("Login attempt started")

    allowed, _remaining_tokens, retry_after = check_token_bucket(client_ip)

    if not allowed:
        logger.warning("Too many login attempts from IP: %s", client_ip)

        raise HTTPException(
            status_code=429,
            detail="Too many login attempts. Please try again later.",
            headers={"Retry-After": str(retry_after)}
        )

    try:
        user = db.query(User).filter(
            User.email == login_data.username
        ).first()

    except SQLAlchemyError:
        logger.exception("Database error during login")

        raise HTTPException(
            status_code=500,
            detail="Internal server error"
        )

    if not user or not verify_password(
        login_data.password,
        user.hashed_password
    ):
        logger.warning("Invalid login credentials")

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not user.is_active:
        logger.warning("Inactive account login attempt")

        raise HTTPException(
            status_code=403,
            detail="Account is inactive"
        )

    token_data = {
        "sub": str(user.id),
        "role": user.role
    }

    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    logger.info("User login successful. User ID: %s", user.id)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


@router.get(
    "/me",
    response_model=APIResponse[UserResponse],
    summary="Get current user profile",
    description="Fetch the profile details of the currently authenticated user."
)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return {
        "success": True,
        "message": "Profile fetched successfully",
        "data": current_user
    }



@router.post(
    "/refresh",
    response_model=APIResponse[dict],
    summary="Refresh access and refresh tokens",
    description="Rotate refresh token and generate new access token."
)
def refresh_access_token(
    token_data: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    old_refresh_token = token_data.refresh_token

    # Check whether token is already revoked
    if is_token_blacklisted(old_refresh_token):
        raise HTTPException(
            status_code=401,
            detail="Refresh token has been revoked. Please login again."
        )

    # Verify refresh token
    payload = verify_refresh_token(old_refresh_token)

    if payload is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token"
        )

    # Validate user ID
    user_id = payload.get("sub")

    if not isinstance(user_id, str) or not user_id.isdigit():
        raise HTTPException(
            status_code=401,
            detail="Invalid refresh token payload"
        )

    user = db.query(User).filter(
        User.id == int(user_id)
    ).first()

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail="User not found or inactive"
        )

    # Generate new tokens
    token_data = {
        "sub": str(user.id),
        "role": user.role
    }

    new_access_token = create_access_token(token_data)
    new_refresh_token = create_refresh_token(token_data)

    # Revoke old refresh token
    current_time = int(datetime.now(UTC).timestamp())
    refresh_expiry = int(payload["exp"])
    remaining_time = refresh_expiry - current_time

    if remaining_time > 0:
        blacklist_token(old_refresh_token, remaining_time)

    return {
        "success": True,
        "message": "Tokens refreshed successfully",
        "data": {
            "access_token": new_access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer"
        }
    }



@router.post(
    "/logout",
    response_model=APIResponse[dict],
    summary="Logout user",
    description="Revoke the current access token and supplied refresh token."
)
def logout(
    token_data: LogoutRequest,
    token: str = Depends(oauth2_scheme),
    current_user: User = Depends(get_current_user)
):
    access_token = token
    refresh_token = token_data.refresh_token

    access_payload = verify_access_token(access_token)
    refresh_payload = verify_refresh_token(refresh_token)

    if access_payload is None or refresh_payload is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    if (
        access_payload.get("sub") != str(current_user.id)
        or refresh_payload.get("sub") != str(current_user.id)
    ):
        raise HTTPException(
            status_code=401,
            detail="Tokens do not belong to the logged-in user"
        )

    current_time = datetime.now(UTC).timestamp()

    access_expiry = int(access_payload["exp"])
    refresh_expiry = int(refresh_payload["exp"])

    access_remaining = access_expiry - int(current_time)
    refresh_remaining = refresh_expiry - int(current_time)

    if access_remaining > 0:
        blacklist_token(access_token, access_remaining)

    if refresh_remaining > 0:
        blacklist_token(refresh_token, refresh_remaining)

    return {
        "success": True,
        "message": "Successfully logged out",
        "data": {
            "logged_out": True
        }
    }
