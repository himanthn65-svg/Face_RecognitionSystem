from pydantic import BaseModel
from uuid import UUID
from datetime import date, datetime
from app.models.attendance import AttendanceStatusEnum


class AttendanceOut(BaseModel):
    attendance_id: UUID
    user_id: UUID
    attendance_date: date
    check_in_time: datetime | None
    status: AttendanceStatusEnum

    class Config:
        from_attributes = True