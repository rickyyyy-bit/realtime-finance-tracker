from datetime import date

import pytest

from app.utils.dates import clamp_due_day, due_date_in_month, month_bounds
from app.utils.money import to_money, usage_percentage


def test_money_rounds_half_up():
    assert str(to_money("2.345")) == "2.35"
    assert str(to_money(10)) == "10.00"


def test_usage_percentage_guard():
    with pytest.raises(ValueError):
        usage_percentage(10, 0)


def test_clamp_due_day_february():
    assert clamp_due_day(2026, 2, 31) == 28      # 2026 is not a leap year
    assert clamp_due_day(2024, 2, 31) == 29      # 2024 is a leap year


def test_due_date_in_month_clamps():
    assert due_date_in_month(2026, 2, 31) == date(2026, 2, 28)


def test_month_bounds():
    first, last = month_bounds(2026, 6)
    assert (first, last) == (date(2026, 6, 1), date(2026, 6, 30))
