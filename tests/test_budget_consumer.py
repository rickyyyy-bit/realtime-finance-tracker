"""Tests the real-time path: a transaction_created event -> budget alert.

Exercises ``budget_consumer.handle_event`` end to end against in-memory SQLite,
which is the consumer logic that runs off Kafka in production.
"""
from datetime import datetime
from decimal import Decimal

from app.kafka.budget_consumer import handle_event
from app.models.budget import Budget
from app.models.category import Category
from app.models.transaction import Transaction


def _seed(db, *, limit="300", spent_amounts=()):
    db.add(Category(id=1, user_id=1, name="Food"))
    db.add(Budget(user_id=1, category_id=1, monthly_limit=Decimal(limit), currency="GBP"))
    for amount in spent_amounts:
        db.add(
            Transaction(
                user_id=1,
                category_id=1,
                amount=Decimal(amount),
                currency="GBP",
                transaction_time=datetime(2026, 6, 22, 12, 0, 0),
            )
        )
    db.commit()


def _event():
    return {
        "event_type": "transaction_created",
        "transaction_id": 1,
        "user_id": 1,
        "category_id": 1,
        "amount": "255.00",
        "currency": "GBP",
        "timestamp": "2026-06-22T12:00:00",
    }


def test_alert_created_when_budget_threshold_crossed(db_session):
    # 255 of a 300 limit == 85% >= 80% threshold -> one alert.
    _seed(db_session, limit="300", spent_amounts=["255.00"])

    handle_event(_event())

    from app.models.alert import Alert

    alerts = db_session.query(Alert).all()
    assert len(alerts) == 1
    assert alerts[0].alert_type == "budget_warning"
    assert "85%" in alerts[0].message
    assert "Food" in alerts[0].message


def test_no_alert_below_threshold(db_session):
    # 30 of 300 == 10% -> no alert.
    _seed(db_session, limit="300", spent_amounts=["30.00"])

    event = _event()
    event["amount"] = "30.00"
    handle_event(event)

    from app.models.alert import Alert

    assert db_session.query(Alert).count() == 0


def test_no_alert_when_no_budget_configured(db_session):
    db_session.add(Category(id=1, user_id=1, name="Food"))
    db_session.add(
        Transaction(
            user_id=1,
            category_id=1,
            amount=Decimal("500.00"),
            currency="GBP",
            transaction_time=datetime(2026, 6, 22, 12, 0, 0),
        )
    )
    db_session.commit()

    handle_event(_event())

    from app.models.alert import Alert

    assert db_session.query(Alert).count() == 0
