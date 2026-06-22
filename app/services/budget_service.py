"""Working out how much of a budget someone's used.

I split this on purpose: the "are they over the line?" maths takes plain numbers and
knows nothing about a database, so I can test the actual rules in milliseconds. Only
`monthly_category_total` reaches into Postgres to add up the month's spend.
"""
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.models.transaction import Transaction
from app.utils.dates import month_bounds
from app.utils.money import to_money


class BudgetService:
    def __init__(self, threshold: float = settings.budget_alert_threshold):
        self.threshold = threshold

    # --- the rules: just numbers in, no database ------------------------
    def calculate_usage(self, total_spent, monthly_limit) -> float:
        limit = Decimal(str(monthly_limit))
        if limit <= 0:
            raise ValueError("Monthly limit must be greater than zero")
        return float(Decimal(str(total_spent)) / limit)

    def should_alert(self, total_spent, monthly_limit) -> bool:
        return self.calculate_usage(total_spent, monthly_limit) >= self.threshold

    def build_message(self, category_name: str, total_spent, monthly_limit) -> str:
        pct = round(self.calculate_usage(total_spent, monthly_limit) * 100)
        return f"You have used {pct}% of your {category_name} budget."

    # --- the one bit that hits the database -----------------------------
    def monthly_category_total(
        self, db: Session, user_id: int, category_id: int, year: int, month: int
    ) -> Decimal:
        first, last = month_bounds(year, month)
        total = (
            db.query(func.coalesce(func.sum(Transaction.amount), 0))
            .filter(
                Transaction.user_id == user_id,
                Transaction.category_id == category_id,
                func.date(Transaction.transaction_time) >= first,
                func.date(Transaction.transaction_time) <= last,
            )
            .scalar()
        )
        return to_money(total)
