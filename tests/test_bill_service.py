from datetime import date

import pytest

from app.services.bill_service import BillService


@pytest.fixture
def service():
    return BillService()


def test_due_soon_inside_window(service):
    # Today 12 June, due 15th, reminder 3 days -> due soon
    assert service.is_bill_due_soon(date(2026, 6, 12), due_day=15, reminder_days=3) is True


def test_not_due_soon_before_window(service):
    assert service.is_bill_due_soon(date(2026, 6, 10), due_day=15, reminder_days=3) is False


def test_due_today_counts_as_due_soon(service):
    assert service.is_bill_due_soon(date(2026, 6, 15), due_day=15, reminder_days=3) is True


def test_short_month_does_not_crash(service):
    # due_day 31 in February must clamp to the 28th instead of raising ValueError
    assert service.is_bill_due_soon(date(2026, 2, 27), due_day=31, reminder_days=3) is True


def test_days_until_due(service):
    assert service.days_until_due(date(2026, 6, 12), due_day=15) == 3


def test_message_pluralisation(service):
    assert service.build_message("Netflix", date(2026, 6, 12), 15, "10.99", "GBP") == (
        "Netflix is due in 3 days: £10.99."
    )
    assert service.build_message("Rent", date(2026, 6, 14), 15, "850.00", "GBP") == (
        "Rent is due in 1 day: £850.00."
    )
