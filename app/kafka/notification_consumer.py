"""Listens for budget_warning / bill_due_soon events and turns them into alerts.

Right now it just writes an Alert row, which is honestly the boring bit — the point
of having it as its own consumer is that this is exactly where you'd later hang the
"actually tell the user" logic: email, push, SMS, whatever. I left that as a clear
seam rather than pretending to build it.

Run it on its own with:  python -m app.kafka.notification_consumer
"""
import json
import logging

from app.config import settings
from app.db.database import SessionLocal
from app.services.alert_service import AlertService

logger = logging.getLogger("kafka.notification_consumer")


def handle_event(event: dict) -> None:
    db = SessionLocal()
    try:
        AlertService().create_alert(
            db,
            user_id=event["user_id"],
            alert_type=event.get("event_type", "notification"),
            message=event.get("message", json.dumps(event)),
        )
    finally:
        db.close()


def run() -> None:  # pragma: no cover - requires a live broker
    from kafka import KafkaConsumer

    consumer = KafkaConsumer(
        settings.topic_budget_warning,
        settings.topic_bill_due_soon,
        bootstrap_servers=settings.kafka_bootstrap_servers,
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        auto_offset_reset="earliest",
        group_id="notification-service",
    )
    logger.info("notification_consumer listening")
    for message in consumer:
        try:
            handle_event(message.value)
        except Exception:  # noqa: BLE001
            logger.exception("Failed to handle event: %s", message.value)


if __name__ == "__main__":  # pragma: no cover
    logging.basicConfig(level=logging.INFO)
    run()
