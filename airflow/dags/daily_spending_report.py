"""Airflow DAG: summarise yesterday's spending per user and persist a report."""
from __future__ import annotations

from datetime import date, datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator


def build_reports() -> None:
    from sqlalchemy import distinct

    from app.db.database import SessionLocal
    from app.models.transaction import Transaction
    from app.services.report_service import ReportService

    yesterday = date.today() - timedelta(days=1)
    report_svc = ReportService()

    db = SessionLocal()
    try:
        user_ids = [u for (u,) in db.query(distinct(Transaction.user_id)).all()]
        for user_id in user_ids:
            content = report_svc.daily_report(db, user_id, yesterday)
            report_svc.save_report(db, user_id, "daily", yesterday, content)
    finally:
        db.close()


with DAG(
    dag_id="daily_spending_report",
    start_date=datetime(2026, 1, 1),
    schedule="0 1 * * *",  # 01:00 every day
    catchup=False,
    tags=["finance", "reports"],
) as dag:
    PythonOperator(task_id="build_reports", python_callable=build_reports)
