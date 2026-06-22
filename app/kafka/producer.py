"""The Kafka producer, with an escape hatch.

The annoying thing about event-driven code is you usually can't run it without a
broker. So when KAFKA_ENABLED is false (the default), publishing just logs the
event instead. Flip it to true in docker-compose and it talks to a real Kafka.
"""
import json
import logging

from app.config import settings

logger = logging.getLogger("kafka.producer")


class NullProducer:
    """The stand-in. Doesn't send anything, just logs what *would* have gone out."""

    def publish(self, topic: str, event: dict) -> None:
        logger.info("[null-producer] %s -> %s", topic, json.dumps(event))


class KafkaEventProducer:
    def __init__(self, bootstrap_servers: str):
        from kafka import KafkaProducer  # only import the real thing if we need it

        self._producer = KafkaProducer(
            bootstrap_servers=bootstrap_servers,
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
            acks="all",
        )

    def publish(self, topic: str, event: dict) -> None:
        self._producer.send(topic, event)
        self._producer.flush()


_producer = None


def get_producer():
    """One producer for the whole app — built on first use, reused after."""
    global _producer
    if _producer is None:
        if settings.kafka_enabled:
            _producer = KafkaEventProducer(settings.kafka_bootstrap_servers)
        else:
            _producer = NullProducer()
    return _producer
