from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class BillCreate(BaseModel):
    user_id: int
    name: str
    category_id: int | None = None
    amount: Decimal = Field(gt=0)
    currency: str = Field(min_length=3, max_length=3)
    frequency: str = "monthly"
    due_day: int = Field(ge=1, le=31)
    reminder_days: int = Field(default=3, ge=0, le=31)


class BillOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    name: str
    category_id: int | None = None
    amount: Decimal
    currency: str
    frequency: str
    due_day: int
    reminder_days: int
    is_active: bool


class BillCreated(BaseModel):
    message: str = "Bill created successfully"
    bill_id: int
