"""Where the app gets put together — every router hangs off here."""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import alerts, bills, budgets, categories, reports, transactions
from app.db.database import create_all


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create the tables on boot so a fresh clone Just Works. In a real deploy you'd
    # drop this and run `alembic upgrade head` instead (the migration's already there).
    create_all()
    yield


app = FastAPI(
    title="Real-Time Finance Tracker",
    description="Event-driven personal finance backend: expenses, budgets, bills, alerts.",
    version="0.1.0",
    lifespan=lifespan,
)

for router in (categories, budgets, transactions, bills, alerts, reports):
    app.include_router(router.router)


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}
