"""Builds daily/monthly spend summaries (pure aggregation + persistence)."""
from collections import defaultdict
from datetime import date
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.budget import Budget
from app.models.report import Report
from app.models.transaction import Transaction
from app.utils.dates import month_bounds
from app.utils.money import to_money


class ReportService:
    # --- pure aggregation (easy to unit test) ----------------------------
    def summarise(self, rows: list[tuple[str, Decimal]]) -> dict:
        """rows = [(category_name, amount), ...] -> totals + per-category breakdown."""
        breakdown: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
        for name, amount in rows:
            breakdown[name] += Decimal(str(amount))
        total = to_money(sum(breakdown.values()) or Decimal("0"))
        return {
            "total_spent": float(total),
            "category_breakdown": {k: float(to_money(v)) for k, v in breakdown.items()},
        }

    def compare_to_budget(self, spent: dict[str, Decimal], budgets: dict[str, Decimal]) -> dict:
        out = {}
        for name, limit in budgets.items():
            s = Decimal(str(spent.get(name, 0)))
            limit_d = Decimal(str(limit))
            usage = float(s / limit_d) if limit_d > 0 else 0.0
            out[name] = {
                "spent": float(to_money(s)),
                "budget": float(to_money(limit_d)),
                "usage": f"{round(usage * 100, 1)}%",
            }
        return out

    # --- DB-backed -------------------------------------------------------
    def daily_report(self, db: Session, user_id: int, day: date) -> dict:
        rows = (
            db.query(Transaction.category_id, func.sum(Transaction.amount))
            .filter(
                Transaction.user_id == user_id,
                func.date(Transaction.transaction_time) == day,
            )
            .group_by(Transaction.category_id)
            .all()
        )
        summary = self.summarise([(str(c), a) for c, a in rows])
        summary.update({"report_type": "daily", "date": day.isoformat()})
        return summary

    def monthly_report(self, db: Session, user_id: int, year: int, month: int) -> dict:
        first, last = month_bounds(year, month)
        spend_rows = (
            db.query(Transaction.category_id, func.sum(Transaction.amount))
            .filter(
                Transaction.user_id == user_id,
                func.date(Transaction.transaction_time) >= first,
                func.date(Transaction.transaction_time) <= last,
            )
            .group_by(Transaction.category_id)
            .all()
        )
        spent = {str(c): Decimal(str(a)) for c, a in spend_rows}
        budget_rows = (
            db.query(Budget.category_id, Budget.monthly_limit)
            .filter(Budget.user_id == user_id)
            .all()
        )
        budgets = {str(c): Decimal(str(b)) for c, b in budget_rows}
        return {
            "report_type": "monthly",
            "month": f"{year:04d}-{month:02d}",
            "total_spent": float(to_money(sum(spent.values()) or Decimal("0"))),
            "categories": self.compare_to_budget(spent, budgets),
        }

    def save_report(
        self, db: Session, user_id: int, report_type: str, report_date: date, content: dict
    ) -> Report:
        report = Report(
            user_id=user_id, report_type=report_type, report_date=report_date, content=content
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        return report
