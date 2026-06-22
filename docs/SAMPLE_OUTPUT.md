# Sample output

Real output captured from this repo (Python 3.12, no Postgres/Kafka needed — the
tests and the API demo run against in-memory SQLite, and the Kafka producer falls
back to a `NullProducer`).

## Test suite + coverage — `pytest`

```
$ pytest
================================ test session starts ================================
collected 31 items

tests/test_analytics.py ...                                                    [  9%]
tests/test_api.py ...                                                          [ 19%]
tests/test_bill_service.py ....                                                [ 32%]
tests/test_budget_consumer.py ...                                             [ 41%]
tests/test_budget_service.py .....                                            [ 58%]
tests/test_report_service.py ....                                             [ 71%]
tests/test_transaction_service.py ...                                         [ 80%]
tests/test_utils.py ......                                                    [100%]

---------- coverage: platform win32, python 3.12 -----------
Name                                  Stmts   Miss   Cover
---------------------------------------------------------
app/kafka/budget_consumer.py             29      0   100%
app/services/budget_service.py           24      0   100%
app/services/transaction_service.py      44      2    95%
app/gcp/analytics.py                     24      7    71%
...
TOTAL                                   600     64    89%
======================== 31 passed in 1.22s ========================
```

## Lint — `ruff check app tests`

```
$ ruff check app tests
All checks passed!
```

## Migrations — `alembic upgrade head`

```
$ DATABASE_URL=sqlite:///./demo.db alembic upgrade head
INFO  [alembic.runtime.migration] Context impl SQLiteImpl.
INFO  [alembic.runtime.migration] Running upgrade  -> 0001, initial schema:
      users, categories, transactions, budgets, bills, alerts, reports
```

## End-to-end API walkthrough

A new £255 expense against a £300 Food budget (85%) crosses the 80% threshold; the
`transaction_created` event is consumed by `budget_consumer`, which writes an alert.

```
$ curl -X GET localhost:8000/health
  <- 200  {"status": "ok"}

$ curl -X POST localhost:8000/categories
  <- 201  {"id": 1, "user_id": 1, "name": "Food", "created_at": "2026-06-22T20:21:01"}

$ curl -X POST localhost:8000/budgets
  <- 201  {"id": 1, "user_id": 1, "category_id": 1, "monthly_limit": "300.00", "currency": "GBP"}

$ curl -X POST localhost:8000/transactions
  <- 201  {"message": "Transaction recorded successfully", "transaction_id": 1}

# the transaction_created event is consumed off Kafka by budget_consumer:

$ curl -X GET 'localhost:8000/alerts?user_id=1'
  <- 200  [{"id": 1, "user_id": 1, "alert_type": "budget_warning",
            "message": "You have used 85% of your Food budget.",
            "is_read": false, "created_at": "2026-06-22T20:21:01"}]

$ curl -X GET 'localhost:8000/transactions/monthly-summary?user_id=1&month=2026-06'
  <- 200  {"user_id": 1, "month": "2026-06", "total_spent": "255.00",
           "category_breakdown": {"1": "255.00"}}
```
