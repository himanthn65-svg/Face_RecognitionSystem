"""
calendar_service.py : one shared source of truth for
  - real days per month (leap years handled by the calendar module)
  - Sundays (automatic weekly off)
  - holidays (added by admin, whole college)
  - working days, leave days, attendance %, and the salary formula
Nothing here is stored per year, so it works for 2026 and every year after.
"""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.attendance import Attendance, AttendanceStatusEnum

SUNDAY = 6  # date.weekday(): Monday=0 ... Sunday=6


def money(value) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# ---------- Month helpers ----------
def month_start_of(d: date) -> date:
    return d.replace(day=1)


def days_in_month(month_start: date) -> int:
    return monthrange(month_start.year, month_start.month)[1]


def month_end_of(month_start: date) -> date:
    return date(month_start.year, month_start.month, days_in_month(month_start))


def count_sundays(month_start: date) -> int:
    end = month_end_of(month_start)
    return sum(1 for i in range((end - month_start).days + 1)
               if (month_start + timedelta(days=i)).weekday() == SUNDAY)


def joined_date_of(user) -> date:
    """Joining date = the date the account was created."""
    created = getattr(user, "created_at", None)
    return created.date() if created else date.today()


# ---------- Holidays ----------
def get_holiday_map(db: Session, start: date, end: date) -> dict:
    """Returns {date: holiday name} for every holiday day inside [start, end]."""
    rows = db.execute(
        text("SELECT name, start_date, end_date FROM holidays "
             "WHERE start_date <= :e AND end_date >= :s"),
        {"s": start, "e": end},
    ).fetchall()
    result = {}
    for name, h_start, h_end in rows:
        d = max(h_start, start)
        last = min(h_end, end)
        while d <= last:
            result.setdefault(d, name)
            d += timedelta(days=1)
    return result


def off_day_reason(db: Session, d: date):
    """None for a normal working day, otherwise the holiday name or 'Sunday'."""
    holiday = get_holiday_map(db, d, d).get(d)
    if holiday:
        return holiday
    if d.weekday() == SUNDAY:
        return "Sunday"
    return None


def working_days_list(db: Session, start: date, end: date) -> list:
    """Days in [start, end] that are not Sundays and not holidays."""
    if end < start:
        return []
    holidays = get_holiday_map(db, start, end)
    days = []
    d = start
    while d <= end:
        if d.weekday() != SUNDAY and d not in holidays:
            days.append(d)
        d += timedelta(days=1)
    return days


# ---------- Month summary + salary formula ----------
def summarize_month(db: Session, user_id, joined_on: date, base_salary,
                    month_start: date, today: date = None) -> dict:
    """
    Attendance + salary numbers for one user and one month.

    Rules:
      - counted only from the joining date
      - Sundays and holidays are never leave, never deducted, and attendance
        marked on them is ignored
      - leave day = working day with no attendance (today is not leave until over)
      - percentage = present / working days up to today (full month when past)
      - salary = prorated base - (leave - 1) * per_day   (1 free leave day)
        plus 1 extra day's pay only after the month ends, with 0 leave days
    """
    today = today or date.today()
    month_start = month_start_of(month_start)
    month_end = month_end_of(month_start)
    dim = days_in_month(month_start)
    base = Decimal(str(base_salary or 0))
    per_day = base / Decimal(dim)

    empty = {
        "month": month_start.strftime("%Y-%m"), "days_in_month": dim,
        "sundays": count_sundays(month_start), "working_days": 0,
        "working_days_to_date": 0, "days_present": 0, "leave_days": 0,
        "attendance_percentage": 0.0, "base_salary": money(base),
        "prorated_base": money(0), "per_day_rate": money(per_day),
        "deduction": money(0), "extra_day_pay": money(0),
        "calculated_salary": money(0), "month_over": today > month_end,
        "employed": False,
    }

    # Not employed yet in this month, or the month has not started
    if joined_on > month_end or today < month_start:
        return empty

    start = max(month_start, joined_on)
    working_all = working_days_list(db, start, month_end)
    working_set = set(working_all)
    elapsed_end = min(month_end, today)
    working_to_date = [d for d in working_all if d <= elapsed_end]

    present_rows = db.query(Attendance.attendance_date).filter(
        Attendance.user_id == user_id,
        Attendance.attendance_date >= start,
        Attendance.attendance_date <= month_end,
        Attendance.status == AttendanceStatusEnum.present,
    ).all()
    present_days = {r[0] for r in present_rows} & working_set  # off-day records ignored
    present_to_date = [d for d in present_days if d <= elapsed_end]

    leave_days = sum(1 for d in working_all if d < today and d not in present_days)
    pct = (len(present_to_date) / len(working_to_date) * 100) if working_to_date else 0.0

    days_employed = (month_end - start).days + 1
    prorated_base = base * Decimal(days_employed) / Decimal(dim)

    deduction = per_day * Decimal(max(leave_days - 1, 0))
    month_over = today > month_end
    extra = per_day if (month_over and leave_days == 0 and working_all) else Decimal(0)

    salary = prorated_base - deduction + extra
    salary = max(Decimal(0), salary)

    empty.update({
        "working_days": len(working_all),
        "working_days_to_date": len(working_to_date),
        "days_present": len(present_days),
        "leave_days": leave_days,
        "attendance_percentage": round(pct, 2),
        "prorated_base": money(prorated_base),
        "deduction": money(deduction),
        "extra_day_pay": money(extra),
        "calculated_salary": money(salary),
        "employed": True,
    })
    return empty