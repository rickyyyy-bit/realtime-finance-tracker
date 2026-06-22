from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class BudgetCreate(BaseModel):
    user_id: int
    category_id: int
    monthly_limit: Decimal = Field(gt=0)
    currency: str = Field(min_length=3, max_length=3)


class BudgetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    category_id: int
    monthly_limit: Decimal
    currency: str
