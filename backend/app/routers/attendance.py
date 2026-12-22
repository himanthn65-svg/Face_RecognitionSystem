from datetime import date
from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session
from app.database import get_db
from app.services import attendance_service
from app.core.dependencies import require_role
from app.models.user import User, RoleEnum
from app.models.attendance import Attendance, AttendanceStatusEnum

router = APIRouter(prefix="/attendance", tags=["Attendance"])

ATTENDEES = (RoleEnum.staff, RoleEnum.student, RoleEnum.hod)


@router.post("/mark-live")
def mark_attendance_live(
    frames: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*ATTENDEES)),
):
    frame_bytes = [f.file.read() for f in frames]
    return attendance_service.mark_attendance_live(db, frame_bytes, current_user)


@router.get("/today-status")
def today_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*ATTENDEES)),
):
    rec = db.query(Attendance).filter(
        Attendance.user_id == current_user.user_id,
        Attendance.attendance_date == date.today(),
        Attendance.status == AttendanceStatusEnum.present,
    ).first()
    return {"marked": rec is not None, "check_in_time": str(rec.check_in_time) if rec else None}