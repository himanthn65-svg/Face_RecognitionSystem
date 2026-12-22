from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.staff import Staff
from app.models.salary import Salary
from app.services import calendar_service


def calculate_salary_for_staff(db: Session, staff: Staff, month_start: date) -> Salary:
    """
    Calculates (or refreshes) the saved salary record for one staff member and month.
    Uses the shared calendar rules: real days in month, Sundays and holidays excluded,
    1 free leave day, extra day only after the month ends, counted from the joining date.
    A finalized record is never changed.
    """
    month_start = calendar_service.month_start_of(month_start)

    existing = db.query(Salary).filter(
        Salary.staff_id == staff.staff_id, Salary.month == month_start
    ).first()
    if existing and existing.is_finalized:
        return existing

    user = db.query(User).filter(User.user_id == staff.user_id).first()
    joined_on = calendar_service.joined_date_of(user)

    s = calendar_service.summarize_month(
        db, staff.user_id, joined_on, staff.base_salary, month_start
    )

    pct = Decimal(str(s["attendance_percentage"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    ratio = (pct / Decimal(100)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    salary_amount = s["calculated_salary"]

    if existing:
        existing.base_salary = staff.base_salary
        existing.working_days = s["working_days"]
        existing.days_present = s["days_present"]
        existing.days_absent = s["leave_days"]
        existing.attendance_ratio = ratio
        existing.attendance_percentage = pct
        existing.calculated_salary = salary_amount
        existing.total_salary = salary_amount
        db.commit()
        db.refresh(existing)
        return existing

    new_salary = Salary(
        staff_id=staff.staff_id, month=month_start, base_salary=staff.base_salary,
        working_days=s["working_days"], days_present=s["days_present"],
        days_absent=s["leave_days"], attendance_ratio=ratio,
        attendance_percentage=pct, calculated_salary=salary_amount,
        total_salary=salary_amount, is_finalized=False,
    )
    db.add(new_salary)
    db.commit()
    db.refresh(new_salary)
    return new_salary


def finalize_salary(db: Session, salary: Salary):
    salary.is_finalized = True
    salary.finalized_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(salary)
    return salary