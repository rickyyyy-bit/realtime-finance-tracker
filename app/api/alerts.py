from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.alert_schema import AlertOut
from app.services.alert_service import AlertService

router = APIRouter(prefix="/alerts", tags=["alerts"])
service = AlertService()


@router.get("", response_model=list[AlertOut])
def list_alerts(user_id: int, unread_only: bool = False, db: Session = Depends(get_db)):
    return service.list_alerts(db, user_id, unread_only)


@router.patch("/{alert_id}/read", response_model=AlertOut)
def mark_alert_read(alert_id: int, db: Session = Depends(get_db)):
    alert = service.mark_read(db, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert
