# Real-Time Expense, Budget & Bill Tracking Platform

![tests](https://github.com/rickyyyy-bit/realtime-finance-tracker/actions/workflows/tests.yml/badge.svg)
![coverage](https://img.shields.io/badge/coverage-89%25-brightgreen)
![python](https://img.shields.io/badge/python-3.12-blue)
![license](https://img.shields.io/badge/license-MIT-green)

I kept overspending on the same few categories every month and never noticing until
the statement landed, so I built the backend I wished my banking app had: it records
expenses, tracks a monthly budget per category, keeps an eye on recurring bills, and
pings me *before* I blow the budget rather than after.

I also used it as an excuse to actually learn the data-engineering stack properly
instead of just reading about it — Kafka for the event flow, Airflow for the nightly
jobs, Alembic for migrations, the whole thing in Docker. Everything below works end to
end; the parts that need a broker or cloud creds have a no-op fallback so you can run
it on a laptop with nothing installed but Python.

**Stack:** Python 3.12 · FastAPI · PostgreSQL · SQLAlchemy 2.0 · Alembic · Kafka ·
Airflow · Docker Compose · Kubernetes · GCP (BigQuery) · pytest · GitHub Actions

---

## Architecture

```
            ┌─────────────┐
 client ───▶│  FastAPI    │── writes ──▶ PostgreSQL (users, categories,
            │  REST API   │              transactions, budgets, bills,
            └──────┬──────┘              alerts, reports)
                   │ publishes ──────────────▶ BigQuery analytics sink
                   ▼                            (streaming insert; off by default)
            transaction_created  ──▶  Kafka
                                        │ consumes
                                        ▼
                              ┌──────────────────────┐
                              │  budget-consumer      │ recomputes monthly spend,
                              │  notification-consumer│ writes budget_warning alerts
                              └──────────────────────┘

            ┌─────────────┐
   Airflow  │ daily_bill_reminder      │ → bill_due_soon alerts
   (cron)   │ daily_spending_report    │ → daily report rows
            │ monthly_category_report  │ → monthly spend-vs-budget rows
            └─────────────┘
```

There are two ways an alert gets created, and I deliberately wanted both. The
**real-time** path: you log a transaction, it emits a Kafka event, a consumer
recomputes how much of the budget you've used and writes an alert if you're past 80%.
The **scheduled** path: Airflow DAGs sweep recurring bills and build the daily/monthly
reports on a cron. Same idea Revolut-style apps use — react instantly to events, but
also batch the heavier number-crunching overnight.

---

## Quick start

> 📄 Don't want to run it? See [docs/SAMPLE_OUTPUT.md](docs/SAMPLE_OUTPUT.md) for
> real captured output (test suite, coverage, migrations, and an end-to-end API run).

### Run the tests (no Postgres or Kafka required)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -q          # 31 tests (pure-logic + SQLite API + consumer), ~89% coverage
ruff check app tests
```

Unit tests cover the business logic (`BudgetService`, `BillService`, `ReportService`,
money/date utils) with no external dependencies. API tests run FastAPI against an
in-memory SQLite database. The Kafka producer falls back to a `NullProducer` when
`KAFKA_ENABLED=false`, so the app and tests run without a broker.

### Run the API alone

```bash
uvicorn app.main:app --reload
# http://localhost:8000/docs  (interactive Swagger UI)
```

### Run the full stack (API + Postgres + Kafka + consumer + Airflow)

```bash
docker compose up --build
```

### Reproduce the Kafka benchmark on Linux

The repository includes shell and Make targets for both steady-state latency and
unthrottled saturation tests:

```bash
make benchmark-up
make benchmark-steady
make benchmark-saturation
make benchmark-down
```

The measured figures, exact expanded commands, methodology, and deliberately
unclaimed Linux tuning experiments are documented in
[`benchmarks/README.md`](benchmarks/README.md).

| Service    | URL                     |
|------------|-------------------------|
| FastAPI    | http://localhost:8000   |
| Swagger UI | http://localhost:8000/docs |
| Airflow    | http://localhost:8080 (admin / admin) |
| PostgreSQL | localhost:5432          |
| Kafka      | localhost:9092          |

---

## Example flow

```bash
# 1. category + budget
curl -X POST localhost:8000/categories -H 'Content-Type: application/json' \
  -d '{"user_id":1,"name":"Food"}'
curl -X POST localhost:8000/budgets -H 'Content-Type: application/json' \
  -d '{"user_id":1,"category_id":1,"monthly_limit":300,"currency":"GBP"}'

# 2. record an expense -> emits transaction_created -> budget consumer checks usage
curl -X POST localhost:8000/transactions -H 'Content-Type: application/json' \
  -d '{"user_id":1,"category_id":1,"amount":28.50,"currency":"GBP",
       "merchant":"Tesco","transaction_time":"2026-06-22T15:30:00"}'

# 3. read alerts
curl 'localhost:8000/alerts?user_id=1'
```

When monthly Food spend reaches £255 of £300 (85%), the budget consumer writes:
`"You have used 85% of your Food budget."`

---

## API endpoints

```
POST   /categories                GET  /categories?user_id=1
POST   /budgets                    GET  /budgets?user_id=1
POST   /transactions              GET  /transactions?user_id=1
GET    /transactions/monthly-summary?user_id=1&month=2026-06
POST   /bills                      GET  /bills?user_id=1
PATCH  /bills/{id}/deactivate
GET    /alerts?user_id=1           PATCH /alerts/{id}/read
GET    /reports/daily?user_id=1&date=2026-06-22
GET    /reports/monthly?user_id=1&month=2026-06
GET    /health
```

---

## Project layout

```
app/
  api/        FastAPI routers (one per resource)
  models/     SQLAlchemy 2.0 ORM models
  schemas/    Pydantic request/response models
  services/   Business logic (pure methods + DB-backed methods)
  kafka/      Producer + budget/notification consumers
  gcp/        BigQuery analytics sink (with no-op fallback)
  db/         Lazy engine, session factory, table creation
  utils/      Money (Decimal) and date (recurring-bill) helpers
airflow/dags/ Three scheduled DAGs
migrations/   Alembic environment + initial schema migration
tests/        pytest suite (unit + API + consumer)
k8s/          Deployment + Service manifests
docs/         GCP deployment notes
```

---

## Decisions I made (and why)

A few things I was deliberate about, since they're the bits I'd want to talk through
in a review:

- **Money is `Decimal`, full stop.** Floats and currency don't mix — `0.1 + 0.2`
  should never show up on someone's budget. Everything goes through `utils/money.py`,
  quantised to 2dp with half-up rounding.
- **Bills don't break in February.** Set a bill for the 31st and the naive version
  blows up in short months. `utils/dates.py` clamps the due day to the last valid day
  instead. Small thing, but it's the kind of edge case that bites you in production.
- **Pure logic split out from the database.** Methods like `BudgetService.should_alert`
  take plain numbers, so I can unit-test the actual rules without spinning up Postgres.
  The DB queries live in their own methods. This is what kept the TDD loop fast.
- **The engine is lazy.** Importing a model never opens a connection or needs a driver,
  so the tests run on a bare machine. Took me a couple of tries to get this right.
- **Optional things fail gracefully.** `KAFKA_ENABLED=false` swaps the real producer
  for one that just logs, and `GCP_ANALYTICS_ENABLED=false` does the same for the
  BigQuery sink. I wanted anyone to be able to clone and run it without a broker or a
  Google account.
- **Alembic for the schema.** There's a real migration in
  [`migrations/`](migrations/versions/0001_initial.py), and CI applies it and rolls it
  back on every PR so it can't silently drift from the models. `create_all()` on
  startup is just a convenience for local runs.

## What I'd do next

Being honest about the rough edges, since no project is ever "done":

- There's no auth yet — `user_id` is passed in directly. Real version needs JWT/OAuth.
- The notification consumer just writes an alert row; I'd fan it out to email/push next.
- Reports are recomputed each run; for real volume I'd cache or materialise them.
- I'd add `ON DELETE` rules and a few more composite indexes once query patterns settle.

---

## Tests

```
tests/test_budget_service.py      budget usage + alert thresholds
tests/test_bill_service.py        due-soon windows, short-month clamping, messages
tests/test_report_service.py      daily/monthly aggregation, spend-vs-budget
tests/test_transaction_service.py creation emits the Kafka event + BigQuery row
tests/test_budget_consumer.py     real-time path: event -> recompute -> alert (SQLite)
tests/test_analytics.py           BigQuery row mapping + no-op sink
tests/test_utils.py               money rounding, date helpers
tests/test_api.py                 full HTTP journey against in-memory SQLite
```

CI (`.github/workflows/tests.yml`) runs ruff + pytest (with coverage) on every push
and PR, and verifies the Alembic migration applies and rolls back cleanly.

## Migrations

```bash
alembic upgrade head     # apply the schema to the configured DATABASE_URL
alembic downgrade base   # roll everything back
```

## Deploying to GCP

See [docs/DEPLOYING_GCP.md](docs/DEPLOYING_GCP.md) for the Cloud Run / Cloud SQL /
Cloud Composer / BigQuery mapping.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the TDD workflow, lint/test commands, and
how to add a database migration.

---

Built by [rickyyyy-bit](https://github.com/rickyyyy-bit) — a personal project to get
properly hands-on with the event-driven / data-engineering stack. Feedback and PRs
are genuinely welcome; if you spot something I got wrong, open an issue and tell me.
