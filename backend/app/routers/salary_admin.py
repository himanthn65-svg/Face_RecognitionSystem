import json
import os
from datetime import date, datetime
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from app.database import get_db
from app.core.dependencies import require_role
from app.models.user import User, RoleEnum
from app.models.staff import Staff
from app.models.hod import HOD
from app.models.salary import Salary
from app.models.audit_log import AuditLog
from app.services import calendar_service, salary_service
from app.services.report_service import REPORTS_DIR
router = APIRouter(prefix="/admin/salary", tags=["Admin Salary"])


def _parse_month(month: str) -> date:
    try:
        y, m = month.split("-")
        return date(int(y), int(m), 1)
    except Exception:
        raise HTTPException(status_code=400, detail="Month must be in YYYY-MM format, for example 2026-12")


def _summary(db: Session, staff: Staff, month_start: date) -> dict:
    return calendar_service.summarize_month(
        db, staff.user_id, calendar_service.joined_date_of(staff.user),
        staff.base_salary, month_start,
    )


def _build_rows(db: Session, month_start: date):
    saved = {
        s.staff_id: s
        for s in db.query(Salary).filter(Salary.month == month_start).all()
    }
    rows = []
    for staff in db.query(Staff).all():
        rec = saved.get(staff.staff_id)
        if rec and rec.is_finalized:
            rows.append({
                "staff_id": str(staff.staff_id), "username": staff.user.username,
                "department": staff.department.value, "base_salary": rec.base_salary,
                "working_days": rec.working_days, "days_present": rec.days_present,
                "leave_days": rec.days_absent,
                "attendance_percentage": rec.attendance_percentage,
                "calculated_salary": rec.calculated_salary, "is_finalized": True,
            })
            continue
        s = _summary(db, staff, month_start)
        if not s["employed"]:
            continue
        rows.append({
            "staff_id": str(staff.staff_id), "username": staff.user.username,
            "department": staff.department.value, "base_salary": staff.base_salary,
            "working_days": s["working_days"], "days_present": s["days_present"],
            "leave_days": s["leave_days"],
            "attendance_percentage": s["attendance_percentage"],
            "calculated_salary": s["calculated_salary"], "is_finalized": False,
        })
    rows.sort(key=lambda r: r["username"].lower())
    return rows


def _listing(db: Session, month_start: date) -> dict:
    rows = _build_rows(db, month_start)
    month_end = calendar_service.month_end_of(month_start)
    return {
        "month": month_start.strftime("%Y-%m"),
        "month_over": date.today() > month_end,
        "all_finalized": bool(rows) and all(r["is_finalized"] for r in rows),
        "rows": rows,
    }


@router.get("/month")
def view_month(
    month: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    return _listing(db, _parse_month(month))


@router.post("/calculate")
def calculate_month(
    month: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    month_start = _parse_month(month)
    for staff in db.query(Staff).all():
        if _summary(db, staff, month_start)["employed"]:
            salary_service.calculate_salary_for_staff(db, staff, month_start)
    return _listing(db, month_start)


@router.post("/finalize")
def finalize_month(
    month: str,
    allow_early: bool = False,
    reason: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    month_start = _parse_month(month)
    month_end = calendar_service.month_end_of(month_start)
    if date.today() <= month_end and not allow_early:
        raise HTTPException(
            status_code=400,
            detail="This month is not over yet. Finalizing early locks today's numbers. Confirm to finalize anyway.",
        )

    done = 0
    for staff in db.query(Staff).all():
        if not _summary(db, staff, month_start)["employed"]:
            continue
        rec = salary_service.calculate_salary_for_staff(db, staff, month_start)
        if not rec.is_finalized:
            salary_service.finalize_salary(db, rec)
            done += 1

    db.add(AuditLog(
        performed_by=current_user.user_id, action="salary_finalized",
        target_table="salary", target_id=month_start.strftime("%Y-%m"),
        new_value=json.dumps({"records_finalized": done, "early": date.today() <= month_end}),
        reason=reason,
    ))
    db.commit()

    result = _listing(db, month_start)
    result["records_finalized"] = done
    return result


MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


@router.get("/yearly-export")
def export_yearly_report(
    year: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    if year < 2000 or year > 2100:
        raise HTTPException(status_code=400, detail="Enter a valid year, for example 2026")

    # finalized (locked) staff salaries for the whole year
    saved = {
        (r.staff_id, r.month): r
        for r in db.query(Salary).filter(
            Salary.month >= date(year, 1, 1), Salary.month <= date(year, 12, 1)
        ).all()
    }

    def amounts_for(user, base_salary, staff_id=None):
        values = []
        for m in range(1, 13):
            month_start = date(year, m, 1)
            rec = saved.get((staff_id, month_start)) if staff_id else None
            if rec and rec.is_finalized:
                values.append(float(rec.calculated_salary))
            else:
                s = calendar_service.summarize_month(
                    db, user.user_id, calendar_service.joined_date_of(user),
                    base_salary, month_start,
                )
                values.append(float(s["calculated_salary"]))
        return values

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Salary {year}"

    headers = ["Username", "Role", "Department", "Base Salary"] + MONTH_LABELS + ["Year Total"]
    ws.append(headers)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill(start_color="1B2636", end_color="1B2636", fill_type="solid")
        c.alignment = Alignment(horizontal="center")

    rows = 0
    for staff in db.query(Staff).all():
        user = staff.user
        ws.append(
            [user.username, "Staff", staff.department.value, float(staff.base_salary)]
            + amounts_for(user, staff.base_salary, staff.staff_id) + [None]
        )
        rows += 1
    for hod in db.query(HOD).all():
        user = hod.user
        ws.append(
            [user.username, "HOD", hod.department.value, float(hod.base_salary)]
            + amounts_for(user, hod.base_salary) + [None]
        )
        rows += 1

    # year total per person (column Q) and a grand total row
    for r in range(2, rows + 2):
        ws.cell(row=r, column=17, value=f"=SUM(E{r}:P{r})")
    total_row = rows + 2
    ws.cell(row=total_row, column=1, value="TOTAL").font = Font(bold=True)
    for col in range(5, 18):
        letter = openpyxl.utils.get_column_letter(col)
        cell = ws.cell(row=total_row, column=col, value=f"=SUM({letter}2:{letter}{rows + 1})")
        cell.font = Font(bold=True)

    for row in ws.iter_rows(min_row=2, min_col=4, max_col=17):
        for cell in row:
            cell.number_format = "#,##0.00"

    ws.cell(row=total_row + 2, column=1,
            value="Finalized months show the locked salary. Other months show the current calculation. Future months show 0.")
    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["C"].width = 14
    for col in range(4, 18):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 13
    ws.freeze_panes = "E2"

    filename = f"salary_yearly_{year}_{datetime.now().strftime('%Y%m%d%H%M%S')}.xlsx"
    filepath = os.path.join(REPORTS_DIR, filename)
    wb.save(filepath)

    return FileResponse(
        path=filepath, filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )