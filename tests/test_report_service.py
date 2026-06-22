from decimal import Decimal

import pytest

from app.services.report_service import ReportService


@pytest.fixture
def service():
    return ReportService()


def test_summarise_totals_and_breakdown(service):
    rows = [("Food", Decimal("28.50")), ("Transport", Decimal("4.20")), ("Food", Decimal("10.00"))]
    result = service.summarise(rows)
    assert result["total_spent"] == pytest.approx(42.70)
    assert result["category_breakdown"]["Food"] == pytest.approx(38.50)


def test_summarise_empty(service):
    assert service.summarise([])["total_spent"] == 0.0


def test_compare_to_budget(service):
    spent = {"Food": Decimal("255"), "Transport": Decimal("62")}
    budgets = {"Food": Decimal("300"), "Transport": Decimal("80")}
    out = service.compare_to_budget(spent, budgets)
    assert out["Food"]["usage"] == "85.0%"
    assert out["Transport"]["usage"] == "77.5%"
