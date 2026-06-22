"""Recurring-bill due-date logic."""
from datetime import date

from app.utils.dates import due_date_in_month


class BillService:
    def is_bill_due_soon(self, today: date, due_day: int, reminder_days: int) -> bool:
        """True if `today` falls within the reminder window before the due date.

        Uses a month-safe due date so a bill set for day 31 doesn't crash in
        February (it lands on the 28th/29th instead).
        """
        due = due_date_in_month(today.year, today.month, due_day)
        reminder_start = due.fromordinal(due.toordinal() - reminder_days)
        return reminder_start <= today <= due

    def days_until_due(self, today: date, due_day: int) -> int:
        due = due_date_in_month(today.year, today.month, due_day)
        return (due - today).days

    def build_message(self, name: str, today: date, due_day: int, amount, currency: str) -> str:
        days = self.days_until_due(today, due_day)
        symbol = {"GBP": "£", "USD": "$", "EUR": "€"}.get(currency, "")
        when = "today" if days == 0 else f"in {days} day{'s' if days != 1 else ''}"
        return f"{name} is due {when}: {symbol}{amount}."
