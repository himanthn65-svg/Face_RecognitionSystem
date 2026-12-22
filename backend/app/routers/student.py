from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from datetime import date
import os

from app.database import get_db
from app.core.dependencies import require_role
from app.models.user import User, RoleEnum
from app.models.student import Student
from app.models.attendance import Attendance
from app.schemas.user_schema import UserProfileUpdate
from app.services import report_service, calendar_service

router = APIRouter(prefix="/student", tags=["Student"])


@router.get("/me")
def get_my_profile(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.student))):
    student = db.query(Student).filter(Student.user_id == current_user.user_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found")
    return {
        "user_id": current_user.user_id, "username": current_user.username, "email": current_user.email,
        "bio": current_user.bio, "department": student.department,
        "profile_photo_path": current_user.profile_photo_path or current_user.face_photo_front_path,
    }


@router.put("/me")
def update_my_profile(data: UserProfileUpdate, db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.student))):
    if data.username and data.username != current_user.username:
        existing = db.query(User).filter(User.username == data.username).first()
        if existing:
            raise HTTPException(status_code=400, detail="Username already taken")
        current_user.username = data.username
    if data.bio is not None:
        current_user.bio = data.bio
    db.commit()
    db.refresh(current_user)
    return {"message": "Profile updated successfully", "username": current_user.username, "bio": current_user.bio}


@router.get("/attendance-summary")
def get_attendance_summary(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.student))):
    s = calendar_service.summarize_month(
        db, current_user.user_id, calendar_service.joined_date_of(current_user),
        0, date.today().replace(day=1),
    )
    return {
        "month": s["month"], "working_days": s["working_days"],
        "working_days_to_date": s["working_days_to_date"],
        "days_present": s["days_present"], "days_absent": s["leave_days"],
        "attendance_percentage": s["attendance_percentage"],
    }


@router.get("/attendance-history")
def get_attendance_history(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.student))):
    records = db.query(Attendance).filter(Attendance.user_id == current_user.user_id).order_by(Attendance.attendance_date.desc()).all()
    return [{"attendance_date": str(r.attendance_date), "check_in_time": str(r.check_in_time) if r.check_in_time else None, "status": r.status.value} for r in records]


@router.get("/attendance/export-pdf")
def export_attendance_pdf(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.student))):
    records = db.query(Attendance).filter(Attendance.user_id == current_user.user_id).order_by(Attendance.attendance_date.desc()).all()
    record_data = [{"attendance_date": str(r.attendance_date), "check_in_time": str(r.check_in_time) if r.check_in_time else None, "status": r.status.value} for r in records]
    student = db.query(Student).filter(Student.user_id == current_user.user_id).first()
    student_info = {"username": current_user.username, "email": current_user.email, "department": student.department.value if student else "N/A"}
    filepath = report_service.generate_student_attendance_pdf(student_info, record_data)
    return FileResponse(path=filepath, filename=os.path.basename(filepath), media_type="application/pdf")