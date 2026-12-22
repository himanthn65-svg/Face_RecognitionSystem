from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from datetime import date, datetime
import os

from app.database import get_db
from app.core.dependencies import require_role
from app.models.user import User, RoleEnum
from app.models.staff import Staff
from app.models.attendance import Attendance
from app.models.salary import Salary
from app.schemas.user_schema import UserProfileUpdate
from app.services import salary_service, report_service, calendar_service

router = APIRouter(prefix="/staff", tags=["Staff"])


def _get_staff(db: Session, current_user: User) -> Staff:
    staff = db.query(Staff).filter(Staff.user_id == current_user.user_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Staff profile not found")
    return staff


def _summary(db: Session, user: User, staff: Staff, month_start: date | None = None):
    return calendar_service.summarize_month(
        db, user.user_id, calendar_service.joined_date_of(user),
        staff.base_salary, month_start or date.today().replace(day=1),
    )


def _parse_month(month: str) -> date:
    try:
        return datetime.strptime(month, "%Y-%m").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="Month must be in YYYY-MM format")


def _months_since_joining(user: User) -> list:
    joined = calendar_service.joined_date_of(user).replace(day=1)
    today = date.today().replace(day=1)
    months = []
    y, m = joined.year, joined.month
    while (y, m) <= (today.year, today.month):
        months.append(date(y, m, 1))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return months


@router.get("/me")
def get_my_profile(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.staff))):
    staff = _get_staff(db, current_user)
    return {
        "user_id": current_user.user_id,
        "username": current_user.username,
        "email": current_user.email,
        "bio": current_user.bio,
        "department": staff.department,
        "designation": staff.designation,
        "base_salary": staff.base_salary,
        "profile_photo_path": current_user.profile_photo_path or current_user.face_photo_front_path,
    }


@router.put("/me")
def update_my_profile(data: UserProfileUpdate, db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.staff))):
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
def get_attendance_summary(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.staff))):
    staff = _get_staff(db, current_user)
    s = _summary(db, current_user, staff)
    return {
        "month": s["month"],
        "working_days": s["working_days"],
        "days_present": s["days_present"],
        "days_absent": s["leave_days"],
        "leave_days": s["leave_days"],
        "attendance_percentage": s["attendance_percentage"],
    }


@router.get("/attendance-history")
def get_attendance_history(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.staff))):
    records = db.query(Attendance).filter(Attendance.user_id == current_user.user_id).order_by(Attendance.attendance_date.desc()).all()
    return [
        {"attendance_date": str(r.attendance_date), "check_in_time": str(r.check_in_time) if r.check_in_time else None, "status": r.status.value}
        for r in records
    ]


@router.get("/salary/summary")
def get_salary_summary(month: str | None = None, db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.staff))):
    staff = _get_staff(db, current_user)
    month_start = _parse_month(month) if month else date.today().replace(day=1)
    s = _summary(db, current_user, staff, month_start)
    return s


@router.get("/salary/current-month")
def get_current_month_salary(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.staff))):
    staff = _get_staff(db, current_user)
    s = _summary(db, current_user, staff)
    return {
        "month": s["month"], "base_salary": staff.base_salary,
        "working_days": s["working_days"], "days_present": s["days_present"],
        "leave_days": s["leave_days"],
        "attendance_percentage": s["attendance_percentage"],
        "calculated_salary": s["calculated_salary"],
        "total_salary": s["calculated_salary"], "is_finalized": False,
    }


@router.get("/salary/history")
def get_salary_history(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.staff))):
    staff = _get_staff(db, current_user)
    saved = {r.month: r for r in db.query(Salary).filter(Salary.staff_id == staff.staff_id).all()}
    result = []
    for month_start in reversed(_months_since_joining(current_user)):
        rec = saved.get(month_start)
        if rec and rec.is_finalized:
            result.append({
                "month": month_start.strftime("%Y-%m"), "base_salary": rec.base_salary,
                "days_present": rec.days_present, "attendance_percentage": rec.attendance_percentage,
                "calculated_salary": rec.calculated_salary, "is_finalized": True,
            })
            continue
        s = _summary(db, current_user, staff, month_start)
        result.append({
            "month": s["month"], "base_salary": staff.base_salary,
            "days_present": s["days_present"], "attendance_percentage": s["attendance_percentage"],
            "calculated_salary": s["calculated_salary"], "is_finalized": False,
        })
    return result


@router.get("/salary/payslip/{month}")
def download_payslip(month: str, db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.staff))):
    staff = _get_staff(db, current_user)
    month_start = _parse_month(month)
    if month_start > date.today().replace(day=1):
        raise HTTPException(status_code=400, detail="Payslip is not available for a future month")
    if month_start < calendar_service.joined_date_of(current_user).replace(day=1):
        raise HTTPException(status_code=404, detail="You had not joined in this month")

    salary = salary_service.calculate_salary_for_staff(db, staff, month_start)
    filepath = report_service.generate_payslip_pdf(current_user, staff, salary)
    return FileResponse(path=filepath, filename=os.path.basename(filepath), media_type="application/pdf")


@router.get("/attendance/export-excel")
def export_attendance_excel(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.staff))):
    records = db.query(Attendance).filter(Attendance.user_id == current_user.user_id).order_by(Attendance.attendance_date.desc()).all()
    record_data = [{"attendance_date": str(r.attendance_date), "check_in_time": str(r.check_in_time) if r.check_in_time else None, "status": r.status.value} for r in records]
    filepath = report_service.generate_attendance_excel(current_user.username, record_data)
    return FileResponse(path=filepath, filename=os.path.basename(filepath), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@router.get("/salary/export-excel")
def export_salary_excel(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.staff))):
    record_data = get_salary_history(db=db, current_user=current_user)
    filepath = report_service.generate_salary_excel(current_user.username, record_data)
    return FileResponse(path=filepath, filename=os.path.basename(filepath), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")