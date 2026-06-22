"""Tests for the GCP BigQuery analytics sink (pure mapping + Null fallback)."""
from app.gcp.analytics import NullAnalyticsSink, to_analytics_row

EVENT = {
    "event_type": "transaction_created",
    "transaction_id": 7,
    "user_id": 1,
    "category_id": 2,
    "amount": "28.50",
    "currency": "GBP",
    "timestamp": "2026-06-22T15:30:00",
}


def test_to_analytics_row_flattens_event():
    row = to_analytics_row(EVENT)
    assert row == {
        "transaction_id": 7,
        "user_id": 1,
        "category_id": 2,
        "amount": 28.50,
        "currency": "GBP",
        "occurred_at": "2026-06-22T15:30:00",
    }


def test_amount_is_numeric_for_warehouse_aggregation():
    # BigQuery aggregates on a numeric column, so amount must not stay a string.
    assert isinstance(to_analytics_row(EVENT)["amount"], float)


def test_null_sink_is_safe_without_credentials():
    # Should not raise and should require no GCP client.
    NullAnalyticsSink().record_transaction(EVENT)
