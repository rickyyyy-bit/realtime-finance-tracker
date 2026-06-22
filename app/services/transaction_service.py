"""Recording a spend. Saves the row, then tells the rest of the system about it —
once over Kafka (so the budget consumer can react) and once into BigQuery (so it
shows up in analytics). The producer/analytics are injectable, which is mostly so
the tests can hand in fakes and assert what got published."""
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.gcp.analytics import get_analytics_sink
from app.kafka.producer import get_producer
from app.models.transaction import Transaction
from app.schemas.transaction_schema import TransactionCreate
from app.utils.dates import month_bounds
from app.utils.money import to_money


class TransactionService:
    def __init__(self, producer=None, analytics=None):
        # Pass these in from a test; otherwise they're resolved lazily below.
        self._producer = producer
        self._analytics = analytics

    @property
    def producer(self):
        if self._producer is None:
            self._producer = get_producer()
        return self._producer

    @property
    def analytics(self):
        if self._analytics is None:
            self._analytics = get_analytics_sink()
        return self._analytics

    def validate(self, data: TransactionCreate) -> None:
        if data.amount <= 0:
            raise ValueError("Transaction amount must be greater than zero")

    def create_transaction(self, db: Session, data: TransactionCreate) -> Transaction:
        self.validate(data)
        txn = Transaction(
            user_id=data.user_id,
            category_id=data.category_id,
            amount=to_money(data.amount),
            currency=data.currency,
            merchant=data.merchant,
            description=data.description,
            transaction_time=data.transaction_time,
        )
        db.add(txn)
        db.commit()
        db.refresh(txn)

        # Commit first, announce second — I don't want to publish an event for a
        # transaction that didn't actually make it into the database.
        event = {
            "event_type": "transaction_created",
            "transaction_id": txn.id,
            "user_id": txn.user_id,
            "category_id": txn.category_id,
            "amount": str(txn.amount),
            "currency": txn.currency,
            "timestamp": txn.transaction_time.isoformat(),
        }
        self.producer.publish(settings.topic_transaction_created, event)
        self.analytics.record_transaction(event)
        return txn

    def list_transactions(self, db: Session, user_id: int) -> list[Transaction]:
        return (
            db.query(Transaction)
            .filter(Transaction.user_id == user_id)
            .order_by(Transaction.transaction_time.desc())
            .all()
        )

    def monthly_summary(self, db: Session, user_id: int, year: int, month: int) -> dict:
        first, last = month_bounds(year, month)
        rows = (
            db.query(Transaction.category_id, func.sum(Transaction.amount))
            .filter(
                Transaction.user_id == user_id,
                func.date(Transaction.transaction_time) >= first,
                func.date(Transaction.transaction_time) <= last,
            )
            .group_by(Transaction.category_id)
            .all()
        )
        breakdown = {str(cat_id): to_money(total) for cat_id, total in rows}
        total_spent = to_money(sum(breakdown.values()))
        return {"breakdown": breakdown, "total_spent": total_spent}
