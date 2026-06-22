"""Mirroring transactions into BigQuery for analytics.

Postgres is great for "what's my balance" but you wouldn't run a year of spending
trends across millions of rows on it — that's what a warehouse is for. So every
transaction also gets streamed to BigQuery here. I copied the same trick as the
Kafka producer: with GCP_ANALYTICS_ENABLED off (the default), it just logs the row
instead, so there's nothing to set up and google-cloud-bigquery is only imported
when you actually turn it on.

To run it for real, set these in the environment::

    GCP_ANALYTICS_ENABLED=true
    GCP_PROJECT=my-project
    BIGQUERY_DATASET=finance
    BIGQUERY_TABLE=transactions
"""
import logging

from app.config import settings

logger = logging.getLogger("gcp.analytics")


def to_analytics_row(event: dict) -> dict:
    """Flatten an event into the row shape BigQuery expects.

    Kept this as a plain function with no I/O so I can test the mapping on its own —
    note amount becomes a float here because the warehouse column is numeric, not a
    string like it is on the wire.
    """
    return {
        "transaction_id": event["transaction_id"],
        "user_id": event["user_id"],
        "category_id": event["category_id"],
        "amount": float(event["amount"]),
        "currency": event["currency"],
        "occurred_at": event["timestamp"],
    }


class NullAnalyticsSink:
    """The do-nothing version — just logs the row so you can see it'd be sent."""

    def record_transaction(self, event: dict) -> None:
        logger.info("[null-analytics] %s", to_analytics_row(event))


class BigQueryAnalyticsSink:
    """The real one: streams rows straight into a BigQuery table."""

    def __init__(self, project: str, dataset: str, table: str):
        from google.cloud import bigquery  # lazy so the import cost only hits if used

        self._client = bigquery.Client(project=project)
        self._table_id = f"{project}.{dataset}.{table}"

    def record_transaction(self, event: dict) -> None:
        errors = self._client.insert_rows_json(self._table_id, [to_analytics_row(event)])
        if errors:
            logger.error("BigQuery insert failed for %s: %s", self._table_id, errors)


_sink = None


def get_analytics_sink():
    """Build the sink once and hand the same one back after that."""
    global _sink
    if _sink is None:
        if settings.gcp_analytics_enabled:
            _sink = BigQueryAnalyticsSink(
                settings.gcp_project, settings.bigquery_dataset, settings.bigquery_table
            )
        else:
            _sink = NullAnalyticsSink()
    return _sink
