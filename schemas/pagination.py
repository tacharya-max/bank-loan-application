
from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class PaginatedData(BaseModel, Generic[T]):
    total: int
    page: int
    limit: int
    items: list[T]
