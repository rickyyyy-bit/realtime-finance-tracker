"""Airflow DAG: monthly per-category spend vs budget report."""
from __future__ import annotations

from datetime import date, datetime

from airflow import DAG
from airflow.operators.python import PythonOperator


def build_monthly_reports() -> None:
    from sqlalchemy import distinct

    from app.db.database import SessionLocal
    from app.models.transaction import Transaction
    from app.services.report_service import ReportService

    today = date.today()
    # Report on the previous month
    year, month = (today.year, today.month - 1) if today.month > 1 else (today.year - 1, 12)
    report_svc = ReportService()

    db = SessionLocal()
    try:
        user_ids = [u for (u,) in db.query(distinct(Transaction.user_id)).all()]
        for user_id in user_ids:
            content = report_svc.monthly_report(db, user_id, year, month)
            report_svc.save_report(db, user_id, "monthly", date(year, month, 1), content)
    finally:
        db.close()


with DAG(
    dag_id="monthly_category_report",
    start_date=datetime(2026, 1, 1),
    schedule="0 2 1 * *",  # 02:00 on the 1st of each month
    catchup=False,
    tags=["finance", "reports"],
) as dag:
    PythonOperator(task_id="build_monthly_reports", python_callable=build_monthly_reports)
