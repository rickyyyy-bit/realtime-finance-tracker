from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    alert_type: str
    message: str
    is_read: bool
    created_at: datetime | None = None
