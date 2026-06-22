"""Date maths for recurring bills. Mostly here because of the day-31 problem."""
import calendar
from datetime import date


def clamp_due_day(year: int, month: int, due_day: int) -> int:
    """Pin a bill's due day to a day that actually exists that month.

    If your rent is due on the 31st, what happens in February? The naive answer is
    `date(2026, 2, 31)`, which just throws. So a 31 lands on the 28th/29th/30th when
    the month is shorter. Annoying little edge case, but it's exactly the sort of
    thing that silently breaks a scheduler in month 2.
    """
    last_day = calendar.monthrange(year, month)[1]
    return min(due_day, last_day)


def due_date_in_month(year: int, month: int, due_day: int) -> date:
    """The actual date a bill falls due in a given month, clamped so it's always valid."""
    return date(year, month, clamp_due_day(year, month, due_day))


def month_bounds(year: int, month: int) -> tuple[date, date]:
    """First and last day of the month — handy for "spend between X and Y" queries."""
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last_day)
