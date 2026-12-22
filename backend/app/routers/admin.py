import os
import json
from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import require_role
from app.models.user import User, RoleEnum
from app.models.staff import Staff
from app.models.student import Student
from app.models.hod import HOD
from app.models.salary import Salary
from app.models.attendance import Attendance, AttendanceStatusEnum
from app.models.audit_log import AuditLog
from app.schemas.staff_schema import StaffBaseSalaryUpdate, StaffRegister
from app.schemas.user_schema import UserProfileUpdate
from app.schemas.hod_schema import HODRegister
from app.schemas.student_schema import StudentRegister
from app.services import auth_service, report_service, calendar_service

router = APIRouter(prefix="/admin", tags=["Admin"])


def _month_summary(db: Session, user: User, base_salary=0):
    """Current-month numbers for one person, using the shared calendar rules."""
    if not user:
        return calendar_service.summarize_month(
            db, None, date.today(), base_salary, date.today().replace(day=1)
        )
    return calendar_service.summarize_month(
        db, user.user_id, calendar_service.joined_date_of(user),
        base_salary, date.today().replace(day=1),
    )


@router.get("/me")
def get_my_profile(current_user: User = Depends(require_role(RoleEnum.admin))):
    return {
        "user_id": current_user.user_id,
        "username": current_user.username,
        "email": current_user.email,
        "bio": current_user.bio,
        "profile_photo_path": current_user.profile_photo_path,
    }


@router.put("/me")
def update_my_profile(
    data: UserProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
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


@router.get("/staff")
def list_all_staff(
    department: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    query = db.query(Staff)
    if department:
        query = query.filter(Staff.department == department)

    result = []
    for staff in query.all():
        user = db.query(User).filter(User.user_id == staff.user_id).first()
        s = _month_summary(db, user, staff.base_salary)
        result.append({
            "staff_id": staff.staff_id,
            "username": user.username if user else None,
            "email": user.email if user else None,
            "department": staff.department,
            "designation": staff.designation,
            "base_salary": staff.base_salary,
            "days_present_this_month": s["days_present"],
            "working_days": s["working_days"],
            "leave_days": s["leave_days"],
            "attendance_percentage": s["attendance_percentage"],
            "calculated_salary": s["calculated_salary"],
        })
    return result


@router.put("/staff/{staff_id}/base-salary")
def update_staff_base_salary(
    staff_id: str,
    data: StaffBaseSalaryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    staff = db.query(Staff).filter(Staff.staff_id == staff_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Staff not found")

    old_salary = staff.base_salary
    staff.base_salary = data.new_base_salary
    db.commit()
    db.refresh(staff)

    audit = AuditLog(
        performed_by=current_user.user_id,
        action="base_salary_updated",
        target_table="staff",
        target_id=str(staff_id),
        old_value=json.dumps({"base_salary": str(old_salary)}),
        new_value=json.dumps({"base_salary": str(data.new_base_salary)}),
        reason=data.reason,
    )
    db.add(audit)
    db.commit()

    return {"message": "Base salary updated successfully", "staff_id": staff.staff_id, "new_base_salary": staff.base_salary}


@router.delete("/staff/{staff_id}")
def admin_delete_staff(
    staff_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    staff = db.query(Staff).filter(Staff.staff_id == staff_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Staff not found")

    user = db.query(User).filter(User.user_id == staff.user_id).first()
    username = user.username if user else "unknown"

    db.query(Salary).filter(Salary.staff_id == staff_id).delete()
    db.query(Attendance).filter(Attendance.user_id == staff.user_id).delete()
    db.delete(staff)
    if user:
        db.delete(user)
    db.commit()

    audit = AuditLog(
        performed_by=current_user.user_id, action="staff_deleted", target_table="staff",
        target_id=staff_id, old_value=json.dumps({"username": username}), new_value=None,
        reason="Deleted by admin",
    )
    db.add(audit)
    db.commit()
    return {"message": f"Staff '{username}' deleted successfully"}


@router.post("/staff")
def admin_create_staff(
    data: StaffRegister,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    new_user, new_staff = auth_service.register_staff(db, data)
    return {"message": "Staff account created. Face registration still required for attendance to work.",
            "user_id": new_user.user_id, "staff_id": new_staff.staff_id}


@router.get("/students")
def list_all_students(
    department: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    query = db.query(Student)
    if department:
        query = query.filter(Student.department == department)

    result = []
    for student in query.all():
        user = db.query(User).filter(User.user_id == student.user_id).first()
        s = _month_summary(db, user, 0)
        result.append({
            "student_id": student.student_id,
            "username": user.username if user else None,
            "email": user.email if user else None,
            "department": student.department,
            "days_present_this_month": s["days_present"],
            "attendance_percentage": s["attendance_percentage"],
        })
    return result


@router.post("/students")
def admin_create_student(
    data: StudentRegister,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    new_user, new_student = auth_service.register_student(db, data)
    return {"message": "Student account created. Face registration still required for attendance to work.",
            "user_id": new_user.user_id, "student_id": new_student.student_id}


@router.delete("/students/{student_id}")
def admin_delete_student(
    student_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    student = db.query(Student).filter(Student.student_id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    user = db.query(User).filter(User.user_id == student.user_id).first()
    username = user.username if user else "unknown"

    db.query(Attendance).filter(Attendance.user_id == student.user_id).delete()
    db.delete(student)
    if user:
        db.delete(user)
    db.commit()

    audit = AuditLog(
        performed_by=current_user.user_id, action="student_deleted", target_table="students",
        target_id=student_id, old_value=json.dumps({"username": username}), new_value=None,
        reason="Deleted by admin",
    )
    db.add(audit)
    db.commit()
    return {"message": f"Student '{username}' deleted successfully"}


@router.get("/hods")
def list_all_hods(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    result = []
    for hod in db.query(HOD).all():
        user = db.query(User).filter(User.user_id == hod.user_id).first()
        s = _month_summary(db, user, hod.base_salary)
        result.append({
            "hod_id": hod.hod_id,
            "username": user.username if user else None,
            "email": user.email if user else None,
            "department": hod.department,
            "base_salary": hod.base_salary,
            "days_present": s["days_present"],
            "working_days": s["working_days"],
            "leave_days": s["leave_days"],
            "attendance_percentage": s["attendance_percentage"],
            "calculated_salary": s["calculated_salary"],
        })
    return result


@router.post("/hod")
def admin_create_hod(
    data: HODRegister,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    new_user, new_hod = auth_service.register_hod(db, data)
    return {"message": "HOD account created. Face registration still required for attendance to work.",
            "user_id": new_user.user_id, "hod_id": new_hod.hod_id}


@router.delete("/hod/{hod_id}")
def admin_delete_hod(
    hod_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    hod = db.query(HOD).filter(HOD.hod_id == hod_id).first()
    if not hod:
        raise HTTPException(status_code=404, detail="HOD not found")

    user = db.query(User).filter(User.user_id == hod.user_id).first()
    username = user.username if user else "unknown"

    db.query(Attendance).filter(Attendance.user_id == hod.user_id).delete()
    db.delete(hod)
    if user:
        db.delete(user)
    db.commit()

    audit = AuditLog(
        performed_by=current_user.user_id, action="hod_deleted", target_table="hods",
        target_id=hod_id, old_value=json.dumps({"username": username}), new_value=None,
        reason="Deleted by admin",
    )
    db.add(audit)
    db.commit()
    return {"message": f"HOD '{username}' deleted successfully"}


@router.get("/audit-logs")
def get_audit_logs(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).all()
    return [
        {
            "audit_id": l.audit_id, "action": l.action, "target_table": l.target_table,
            "target_id": l.target_id, "reason": l.reason, "created_at": l.created_at,
        }
        for l in logs
    ]


@router.delete("/audit-logs/{audit_id}")
def admin_delete_audit_log(
    audit_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    log = db.query(AuditLog).filter(AuditLog.audit_id == audit_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Audit log not found")
    db.delete(log)
    db.commit()
    return {"message": "Audit log deleted"}


@router.get("/analytics/overview")
def get_analytics_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    today = date.today()
    month_start = today.replace(day=1)

    total_staff = db.query(Staff).count()
    total_students = db.query(Student).count()
    total_hods = db.query(HOD).count()
    present_today = db.query(Attendance).filter(
        Attendance.attendance_date == today,
        Attendance.status == AttendanceStatusEnum.present,
    ).count()

    payroll = 0.0
    pcts = []
    for staff in db.query(Staff).all():
        user = db.query(User).filter(User.user_id == staff.user_id).first()
        s = _month_summary(db, user, staff.base_salary)
        payroll += float(s["calculated_salary"])
        pcts.append(s["attendance_percentage"])
    for hod in db.query(HOD).all():
        user = db.query(User).filter(User.user_id == hod.user_id).first()
        s = _month_summary(db, user, hod.base_salary)
        payroll += float(s["calculated_salary"])
        pcts.append(s["attendance_percentage"])
    avg_attendance = round(sum(pcts) / len(pcts), 2) if pcts else 0

    return {
        "total_staff": total_staff,
        "total_students": total_students,
        "total_hods": total_hods,
        "present_today": present_today,
        "month": month_start.strftime("%Y-%m"),
        "total_payroll_this_month": round(payroll, 2),
        "average_attendance_percentage": avg_attendance,
    }

@router.get("/analytics/charts")
def get_analytics_charts(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    from datetime import timedelta
    from sqlalchemy import func

    today = date.today()

    # 1) people present per day, last 14 days
    start = today - timedelta(days=13)
    counts = {
        d: c for d, c in db.query(Attendance.attendance_date, func.count(Attendance.attendance_id))
        .filter(
            Attendance.attendance_date >= start,
            Attendance.attendance_date <= today,
            Attendance.status == AttendanceStatusEnum.present,
        )
        .group_by(Attendance.attendance_date).all()
    }
    trend = []
    for i in range(14):
        d = start + timedelta(days=i)
        trend.append({"date": d.strftime("%d %b"), "present": counts.get(d, 0)})

    # 2) this month's salary payout per department (staff + HODs)
    by_dept = {}
    for staff in db.query(Staff).all():
        user = db.query(User).filter(User.user_id == staff.user_id).first()
        s = _month_summary(db, user, staff.base_salary)
        key = staff.department.value
        by_dept[key] = by_dept.get(key, 0.0) + float(s["calculated_salary"])
    for hod in db.query(HOD).all():
        user = db.query(User).filter(User.user_id == hod.user_id).first()
        s = _month_summary(db, user, hod.base_salary)
        key = hod.department.value
        by_dept[key] = by_dept.get(key, 0.0) + float(s["calculated_salary"])
    salary = [{"department": k, "amount": round(v, 2)} for k, v in sorted(by_dept.items())]

    # 3) today: present vs not yet present (staff + students + HODs)
    total_people = db.query(Staff).count() + db.query(Student).count() + db.query(HOD).count()
    present_today = db.query(Attendance).filter(
        Attendance.attendance_date == today,
        Attendance.status == AttendanceStatusEnum.present,
    ).count()

    return {
        "attendance_trend": trend,
        "salary_by_department": salary,
        "today": {
            "present": present_today,
            "absent": max(total_people - present_today, 0),
            "off_day": calendar_service.off_day_reason(db, today),
        },
    }
@router.get("/reports/overview-pdf")
def export_overview_pdf(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    staff_data = []
    for staff in db.query(Staff).all():
        user = db.query(User).filter(User.user_id == staff.user_id).first()
        s = _month_summary(db, user, staff.base_salary)
        staff_data.append({
            "username": user.username if user else "Unknown", "department": staff.department.value,
            "base_salary": staff.base_salary, "days_present": s["days_present"],
            "attendance_percentage": s["attendance_percentage"], "calculated_salary": s["calculated_salary"],
        })

    hod_data = []
    for hod in db.query(HOD).all():
        user = db.query(User).filter(User.user_id == hod.user_id).first()
        s = _month_summary(db, user, hod.base_salary)
        hod_data.append({
            "username": user.username if user else "Unknown", "department": hod.department.value,
            "base_salary": hod.base_salary, "days_present": s["days_present"],
            "attendance_percentage": s["attendance_percentage"], "calculated_salary": s["calculated_salary"],
        })

    student_data = []
    for student in db.query(Student).all():
        user = db.query(User).filter(User.user_id == student.user_id).first()
        s = _month_summary(db, user, 0)
        student_data.append({
            "username": user.username if user else "Unknown", "department": student.department.value,
            "attendance_percentage": s["attendance_percentage"],
        })

    filepath = report_service.generate_org_overview_pdf(staff_data, student_data, hod_data)
    return FileResponse(path=filepath, filename=os.path.basename(filepath), media_type="application/pdf")