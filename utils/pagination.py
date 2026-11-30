
from fastapi import Query


def pagination(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100)
):
    skip = (page - 1) * limit

    return {
        "page": page,
        "limit": limit,
        "skip": skip
    }
