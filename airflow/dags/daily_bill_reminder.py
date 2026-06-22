"""Airflow DAG: once per day, alert on bills due within their reminder window."""
from __future__ import annotations

from datetime import date, datetime

from airflow import DAG
from airflow.operators.python import PythonOperator


def check_bills() -> None:
    from app.db.database import SessionLocal
    from app.models.bill import Bill
    from app.services.alert_service import AlertService
    from app.services.bill_service import BillService

    today = date.today()
    bill_svc, alert_svc = BillService(), AlertService()

    db = SessionLocal()
    try:
        bills = db.query(Bill).filter(Bill.is_active.is_(True)).all()
        for bill in bills:
            if bill_svc.is_bill_due_soon(today, bill.due_day, bill.reminder_days):
                message = bill_svc.build_message(
                    bill.name, today, bill.due_day, bill.amount, bill.currency
                )
                alert_svc.create_alert(db, bill.user_id, "bill_due_soon", message)
    finally:
        db.close()


with DAG(
    dag_id="daily_bill_reminder",
    start_date=datetime(2026, 1, 1),
    schedule="0 7 * * *",  # 07:00 every day
    catchup=False,
    tags=["finance", "bills"],
) as dag:
    PythonOperator(task_id="check_bills", python_callable=check_bills)
