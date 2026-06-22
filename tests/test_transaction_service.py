from datetime import datetime
from decimal import Decimal

from app.schemas.transaction_schema import TransactionCreate
from app.services.transaction_service import TransactionService


def _data(amount="28.50"):
    return TransactionCreate(
        user_id=1,
        category_id=1,
        amount=Decimal(amount),
        currency="GBP",
        merchant="Tesco",
        transaction_time=datetime(2026, 6, 22, 15, 30, 0),
    )


def test_create_publishes_transaction_created_event(fake_session, fake_producer):
    service = TransactionService(producer=fake_producer)
    txn = service.create_transaction(fake_session, _data())

    assert txn.id == 1
    assert len(fake_producer.events) == 1
    topic, event = fake_producer.events[0]
    assert topic == "transaction_created"
    assert event["event_type"] == "transaction_created"
    assert event["transaction_id"] == 1
    assert event["amount"] == "28.50"


def test_amount_is_stored_as_money(fake_session, fake_producer):
    service = TransactionService(producer=fake_producer)
    txn = service.create_transaction(fake_session, _data("28.5"))
    assert str(txn.amount) == "28.50"


def test_create_mirrors_transaction_to_analytics(fake_session, fake_producer, fake_analytics):
    service = TransactionService(producer=fake_producer, analytics=fake_analytics)
    service.create_transaction(fake_session, _data())

    assert len(fake_analytics.rows) == 1
    assert fake_analytics.rows[0]["transaction_id"] == 1
