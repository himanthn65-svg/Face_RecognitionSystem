import os
from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import require_role
from app.models.user import User, RoleEnum
from app.models.hod import HOD
from app.models.staff import Staff
from app.models.student import Student
from app.models.attendance import Attendance
from app.schemas.user_schema import UserProfileUpdate
from app.services import report_service, calendar_service

router = APIRouter(prefix="/hod", tags=["HOD"])


def _summary(db: Session, user: User, base_salary=0):
    """Current-month numbers for one person, using the shared calendar rules."""
    return calendar_service.summarize_month(
        db, user.user_id, calendar_service.joined_date_of(user),
        base_salary, date.today().replace(day=1),
    )


def _get_hod(db: Session, current_user: User) -> HOD:
    hod = db.query(HOD).filter(HOD.user_id == current_user.user_id).first()
    if not hod:
        raise HTTPException(status_code=404, detail="HOD profile not found")
    return hod


@router.get("/me")
def get_my_profile(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.hod))):
    hod = _get_hod(db, current_user)
    return {
        "user_id": current_user.user_id,
        "username": current_user.username,
        "email": current_user.email,
        "bio": current_user.bio,
        "department": hod.department,
        "base_salary": hod.base_salary,
        "profile_photo_path": current_user.profile_photo_path or current_user.face_photo_front_path,
    }


@router.put("/me")
def update_my_profile(data: UserProfileUpdate, db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.hod))):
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


def _department_staff_rows(db: Session, hod: HOD):
    rows = []
    for staff in db.query(Staff).filter(Staff.department == hod.department).all():
        user = db.query(User).filter(User.user_id == staff.user_id).first()
        if not user:
            continue
        s = _summary(db, user, staff.base_salary)
        rows.append({
            "staff_id": staff.staff_id, "username": user.username,
            "base_salary": staff.base_salary, "working_days": s["working_days"],
            "days_present": s["days_present"], "leave_days": s["leave_days"],
            "attendance_percentage": s["attendance_percentage"],
            "calculated_salary": s["calculated_salary"],
        })
    return rows


@router.get("/department-staff")
def get_department_staff(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.hod))):
    return _department_staff_rows(db, _get_hod(db, current_user))


@router.get("/department-salary-summary")
def get_department_salary_summary(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.hod))):
    hod = _get_hod(db, current_user)
    rows = _department_staff_rows(db, hod)
    total_payroll = sum(float(r["calculated_salary"]) for r in rows)
    avg_attendance = round(sum(r["attendance_percentage"] for r in rows) / len(rows), 2) if rows else 0
    return {
        "department": hod.department, "month": date.today().strftime("%Y-%m"),
        "total_staff": len(rows), "total_payroll": round(total_payroll, 2),
        "average_attendance_percentage": avg_attendance,
    }


@router.get("/department-salary-report/export-excel")
def export_department_salary_excel(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.hod))):
    hod = _get_hod(db, current_user)
    staff_data = _department_staff_rows(db, hod)
    filepath = report_service.generate_department_salary_excel(hod.department.value, staff_data)
    return FileResponse(path=filepath, filename=os.path.basename(filepath), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@router.get("/attendance-summary")
def get_my_attendance_summary(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.hod))):
    hod = _get_hod(db, current_user)
    s = _summary(db, current_user, hod.base_salary)
    return {
        "month": s["month"], "working_days": s["working_days"], "days_present": s["days_present"],
        "days_absent": s["leave_days"], "leave_days": s["leave_days"],
        "attendance_percentage": s["attendance_percentage"],
    }


@router.get("/attendance-history")
def get_my_attendance_history(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.hod))):
    records = db.query(Attendance).filter(Attendance.user_id == current_user.user_id).order_by(Attendance.attendance_date.desc()).all()
    return [{"attendance_date": str(r.attendance_date), "check_in_time": str(r.check_in_time) if r.check_in_time else None, "status": r.status.value} for r in records]


@router.get("/department-students")
def get_department_students(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.hod))):
    hod = _get_hod(db, current_user)
    result = []
    for student in db.query(Student).filter(Student.department == hod.department).all():
        user = db.query(User).filter(User.user_id == student.user_id).first()
        if not user:
            continue
        s = _summary(db, user, 0)
        result.append({
            "student_id": student.student_id, "username": user.username,
            "days_present": s["days_present"], "working_days": s["working_days"],
            "attendance_percentage": s["attendance_percentage"],
        })
    return result


@router.get("/salary-summary")
def get_my_salary_summary(db: Session = Depends(get_db), current_user: User = Depends(require_role(RoleEnum.hod))):
    hod = _get_hod(db, current_user)
    s = _summary(db, current_user, hod.base_salary)
    return {
        "month": s["month"], "base_salary": hod.base_salary,
        "working_days": s["working_days"], "days_present": s["days_present"],
        "leave_days": s["leave_days"],
        "attendance_percentage": s["attendance_percentage"],
        "prorated_base": s["prorated_base"], "per_day_rate": s["per_day_rate"],
        "deduction": s["deduction"], "extra_day_pay": s["extra_day_pay"],
        "calculated_salary": s["calculated_salary"],
    }