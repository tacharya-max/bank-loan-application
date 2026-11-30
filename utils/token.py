
from datetime import UTC, datetime, timedelta

import jwt
from jwt import InvalidTokenError

from config import settings
from uuid import uuid4

SECRET_KEY = settings.SECRET_KEY
ALGORITHM = settings.ALGORITHM

ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES
REFRESH_TOKEN_EXPIRE_DAYS = settings.REFRESH_TOKEN_EXPIRE_DAYS

if not SECRET_KEY:
    raise ValueError("SECRET_KEY is missing in .env")


# Create Access Token
def create_access_token(data: dict) -> str:

    token_data = data.copy()
    token_data["type"] = "access"

    expire = datetime.now(UTC) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    token_data["exp"] = expire

    return jwt.encode(
        token_data,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


# Create Refresh Token
def create_refresh_token(data: dict) -> str:

    token_data = data.copy()
    token_data["type"] = "refresh"
    token_data["jti"] = str(uuid4())

    expire = datetime.now(UTC) + timedelta(
        days=REFRESH_TOKEN_EXPIRE_DAYS
    )

    token_data["exp"] = expire

    return jwt.encode(
        token_data,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


# Verify Access Token
def verify_access_token(token: str) -> dict | None:

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        if payload.get("type") != "access":
            return None

        return payload

    except InvalidTokenError:
        return None


# Verify Refresh Token
def verify_refresh_token(token: str) -> dict | None:

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        if payload.get("type") != "refresh":
            return None

        return payload

    except InvalidTokenError:
        return None
