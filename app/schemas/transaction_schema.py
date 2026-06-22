from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class TransactionCreate(BaseModel):
    user_id: int
    category_id: int
    amount: Decimal = Field(gt=0, description="Must be a positive amount")
    currency: str = Field(min_length=3, max_length=3)
    merchant: str | None = None
    description: str | None = None
    transaction_time: datetime


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    category_id: int
    amount: Decimal
    currency: str
    merchant: str | None = None
    description: str | None = None
    transaction_time: datetime


class TransactionCreated(BaseModel):
    message: str = "Transaction recorded successfully"
    transaction_id: int


class MonthlySummary(BaseModel):
    user_id: int
    month: str
    total_spent: Decimal
    category_breakdown: dict[str, Decimal]
