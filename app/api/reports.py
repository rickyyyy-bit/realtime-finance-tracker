from datetime import date as date_type

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["reports"])
service = ReportService()


@router.get("/daily")
def daily_report(user_id: int, date: str, db: Session = Depends(get_db)):
    day = date_type.fromisoformat(date)
    return service.daily_report(db, user_id, day)


@router.get("/monthly")
def monthly_report(user_id: int, month: str, db: Session = Depends(get_db)):
    year, mon = int(month[0:4]), int(month[5:7])
    return service.monthly_report(db, user_id, year, mon)
