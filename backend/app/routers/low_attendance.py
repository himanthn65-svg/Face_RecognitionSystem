from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import require_role
from app.models.user import User, RoleEnum
from app.models.staff import Staff
from app.models.student import Student
from app.models.hod import HOD
from app.services import calendar_service

router = APIRouter(tags=["Low Attendance"])

LIMIT = 75  # same limit as the warning banner


def _row(db: Session, user: User, role: str, department: str):
    s = calendar_service.summarize_month(
        db, user.user_id, calendar_service.joined_date_of(user),
        0, date.today().replace(day=1),
    )
    pct = float(s["attendance_percentage"])
    missed = int(s["leave_days"])
    if pct < LIMIT and missed > 0:
        return {
            "username": user.username, "role": role, "department": department,
            "attendance_percentage": pct, "missed_days": missed,
        }
    return None


def _collect(db: Session, department=None, include_hods=True):
    rows = []

    staff_q = db.query(Staff)
    student_q = db.query(Student)
    if department is not None:
        staff_q = staff_q.filter(Staff.department == department)
        student_q = student_q.filter(Student.department == department)

    for st in staff_q.all():
        r = _row(db, st.user, "Staff", st.department.value)
        if r:
            rows.append(r)
    for sd in student_q.all():
        r = _row(db, sd.user, "Student", sd.department.value)
        if r:
            rows.append(r)
    if include_hods:
        for h in db.query(HOD).all():
            r = _row(db, h.user, "HOD", h.department.value)
            if r:
                rows.append(r)

    rows.sort(key=lambda r: r["attendance_percentage"])
    return rows


@router.get("/admin/low-attendance")
def admin_low_attendance(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    return {"limit": LIMIT, "month": date.today().strftime("%Y-%m"), "rows": _collect(db)}


@router.get("/hod/low-attendance")
def hod_low_attendance(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.hod)),
):
    hod = db.query(HOD).filter(HOD.user_id == current_user.user_id).first()
    if not hod:
        raise HTTPException(status_code=404, detail="HOD profile not found")
    return {
        "limit": LIMIT, "month": date.today().strftime("%Y-%m"),
        "rows": _collect(db, department=hod.department, include_hods=False),
    }