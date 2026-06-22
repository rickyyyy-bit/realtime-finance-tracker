import pytest

from app.services.budget_service import BudgetService


@pytest.fixture
def service():
    return BudgetService()


def test_calculate_usage(service):
    assert service.calculate_usage(255, 300) == pytest.approx(0.85)


def test_should_alert_at_or_above_threshold(service):
    assert service.should_alert(255, 300) is True   # 85%
    assert service.should_alert(240, 300) is True    # exactly 80%


def test_should_not_alert_below_threshold(service):
    assert service.should_alert(100, 300) is False


def test_zero_limit_raises(service):
    with pytest.raises(ValueError):
        service.calculate_usage(50, 0)


def test_build_message(service):
    assert service.build_message("Food", 255, 300) == "You have used 85% of your Food budget."
