# Contributing

Thanks for taking a look! This is a portfolio project, but it's set up like a real
service — contributions and review feedback are welcome.

## Getting started

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pre-commit install        # optional: ruff lint/format on every commit
```

## Development workflow (TDD)

This project is test-driven: write or update a test first, watch it fail, then make
it pass. Business logic is split into **pure methods** (plain numbers, no I/O) and
**DB-backed methods**, so most behaviour is unit-tested without Postgres or Kafka.

```bash
pytest                 # full suite with coverage (no external services needed)
pytest tests/test_budget_service.py -q   # a single file
ruff check app tests   # lint
ruff format app tests  # auto-format
```

Before opening a PR, make sure all three pass:

```bash
ruff check app tests && pytest -q
```

## Database changes

The schema is managed by Alembic. After editing a model in `app/models/`, generate
and review a migration:

```bash
alembic revision --autogenerate -m "describe the change"
alembic upgrade head
```

Keep models and migrations in sync — CI applies and rolls back migrations on every PR.

## Guidelines

- **Money is always `Decimal`**, never `float` (see `app/utils/money.py`).
- Keep new business logic in `app/services/`, with pure helpers separated from DB calls.
- Optional integrations (Kafka, GCP/BigQuery) must keep their no-op fallback so the
  app and tests run with no broker and no cloud credentials.
- One logical change per PR; include tests and a short description.

## Running the full stack

```bash
docker compose up --build     # API + Postgres + Kafka + consumer + Airflow
```

See [docs/DEPLOYING_GCP.md](docs/DEPLOYING_GCP.md) for the cloud mapping.
