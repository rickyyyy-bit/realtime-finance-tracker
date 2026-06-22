"""The real-time half of the app. Sits on the `transaction_created` topic, and every
time a spend comes through it re-adds the month's total for that category and drops a
warning if you've crossed the line. This is the piece that makes an alert show up a
second after you log the expense, instead of the next morning.

Run it on its own with:  python -m app.kafka.budget_consumer
"""
import json
import logging

from app.config import settings
from app.db.database import SessionLocal
from app.models.budget import Budget
from app.models.category import Category
from app.services.alert_service import AlertService
from app.services.budget_service import BudgetService

logger = logging.getLogger("kafka.budget_consumer")


def handle_event(event: dict) -> None:
    """The actual logic, deliberately kept separate from the Kafka loop below so I
    can call it straight from a test with a plain dict — no broker needed."""
    user_id = event["user_id"]
    category_id = event["category_id"]
    ts = event.get("timestamp", "")
    year, month = (int(ts[0:4]), int(ts[5:7])) if ts else (None, None)

    db = SessionLocal()
    try:
        # No budget set for this category? Then there's nothing to warn about.
        budget = (
            db.query(Budget)
            .filter(Budget.user_id == user_id, Budget.category_id == category_id)
            .first()
        )
        if budget is None:
            return

        budget_svc = BudgetService()
        spent = budget_svc.monthly_category_total(db, user_id, category_id, year, month)
        if not budget_svc.should_alert(spent, budget.monthly_limit):
            return

        category = db.get(Category, category_id)
        name = category.name if category else f"category {category_id}"
        message = budget_svc.build_message(name, spent, budget.monthly_limit)
        AlertService().create_alert(db, user_id, "budget_warning", message)
        logger.info("Created budget alert for user %s: %s", user_id, message)
    finally:
        db.close()


def run() -> None:  # pragma: no cover - requires a live broker
    from kafka import KafkaConsumer

    consumer = KafkaConsumer(
        settings.topic_transaction_created,
        bootstrap_servers=settings.kafka_bootstrap_servers,
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        auto_offset_reset="earliest",
        group_id="budget-alert-service",
    )
    logger.info("budget_consumer listening on %s", settings.topic_transaction_created)
    for message in consumer:
        # One bad message shouldn't take the whole consumer down — log it and keep
        # going so the next event still gets processed.
        try:
            handle_event(message.value)
        except Exception:  # noqa: BLE001
            logger.exception("Failed to handle event: %s", message.value)


if __name__ == "__main__":  # pragma: no cover
    logging.basicConfig(level=logging.INFO)
    run()
