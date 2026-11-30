
from typing import Generic, TypeVar

from pydantic import BaseModel,ConfigDict

T = TypeVar("T")

class SecureRequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

class APIResponse(BaseModel, Generic[T]):
    success: bool
    message: str
    data: T | None = None


class ErrorResponse(BaseModel):
    success: bool = False
    message: str
    details: str | None = None
