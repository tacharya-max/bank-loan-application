
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict
from schemas.common import SecureRequestModel

# Common secure request schema
class SecureRequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Address(SecureRequestModel):
    city: str
    state: str
    pincode: str = Field(pattern=r"^\d{6}$")


class LoanCreate(SecureRequestModel):
    loan_type: str
    loan_amount: Decimal = Field(gt=0)
    address: Address


class LoanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    application_id: int
    user_id: int
    loan_type: str
    loan_amount: Decimal
    loan_status: str
    city: str
    state: str
    pincode: str


class LoanUpdate(SecureRequestModel):
    loan_type: str | None = None
    loan_amount: Decimal | None = Field(default=None, gt=0)
    address: Address | None = None


class LoanStatusUpdate(SecureRequestModel):
    loan_status: Literal["Pending", "Approved", "Rejected"]

class LoanAssignmentRequest(SecureRequestModel):
    officer_id: int = Field(gt=0)
