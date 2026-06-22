"""Creates, lists and marks alerts."""
from sqlalchemy.orm import Session

from app.models.alert import Alert


class AlertService:
    def create_alert(self, db: Session, user_id: int, alert_type: str, message: str) -> Alert:
        alert = Alert(user_id=user_id, alert_type=alert_type, message=message)
        db.add(alert)
        db.commit()
        db.refresh(alert)
        return alert

    def list_alerts(self, db: Session, user_id: int, unread_only: bool = False) -> list[Alert]:
        q = db.query(Alert).filter(Alert.user_id == user_id)
        if unread_only:
            q = q.filter(Alert.is_read.is_(False))
        return q.order_by(Alert.created_at.desc()).all()

    def mark_read(self, db: Session, alert_id: int) -> Alert | None:
        alert = db.get(Alert, alert_id)
        if alert is None:
            return None
        alert.is_read = True
        db.commit()
        db.refresh(alert)
        return alert
