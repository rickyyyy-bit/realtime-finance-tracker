"""The "does the whole thing actually work over HTTP" tests.

I point the engine at an in-memory SQLite DB and let transactions publish through
the NullProducer, so this exercises the real routers, schemas and services end to
end without needing Postgres or a broker running. The full_user_journey test is the
one I'd point someone at to see the app work in one go.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool


@pytest.fixture
def client():
    import app.db.database as dbmod

    dbmod._engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    dbmod._SessionFactory = None  # force rebind to the test engine

    from app.main import app

    with TestClient(app) as c:
        yield c


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_full_user_journey(client):
    cat = client.post("/categories", json={"user_id": 1, "name": "Food"}).json()
    cid = cat["id"]

    client.post(
        "/budgets",
        json={"user_id": 1, "category_id": cid, "monthly_limit": 300, "currency": "GBP"},
    )

    r = client.post(
        "/transactions",
        json={
            "user_id": 1,
            "category_id": cid,
            "amount": 28.50,
            "currency": "GBP",
            "merchant": "Tesco",
            "transaction_time": "2026-06-22T15:30:00",
        },
    )
    assert r.status_code == 201
    assert r.json()["transaction_id"] == 1

    summary = client.get(
        "/transactions/monthly-summary", params={"user_id": 1, "month": "2026-06"}
    ).json()
    assert summary["total_spent"] == "28.50"

    bill = client.post(
        "/bills",
        json={
            "user_id": 1,
            "name": "Netflix",
            "category_id": cid,
            "amount": 10.99,
            "currency": "GBP",
            "frequency": "monthly",
            "due_day": 15,
            "reminder_days": 3,
        },
    )
    assert bill.status_code == 201


def test_negative_amount_rejected(client):
    cat = client.post("/categories", json={"user_id": 1, "name": "Food"}).json()
    r = client.post(
        "/transactions",
        json={
            "user_id": 1,
            "category_id": cat["id"],
            "amount": -5,
            "currency": "GBP",
            "transaction_time": "2026-06-22T15:30:00",
        },
    )
    assert r.status_code == 422  # pydantic validation (amount must be > 0)
