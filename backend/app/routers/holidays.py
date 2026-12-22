import json
from datetime import date, datetime, timezone
from calendar import monthrange

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import require_role
from app.models.user import User, RoleEnum
from app.models.holiday import Holiday
from app.models.salary import Salary
from app.models.audit_log import AuditLog
from app.schemas.holiday_schema import HolidayCreate, HolidayUpdate, HolidayOut

router = APIRouter(prefix="/holidays", tags=["Holidays"])


def _snapshot(h: Holiday) -> dict:
    return {
        "name": h.name,
        "holiday_type": h.holiday_type,
        "start_date": str(h.start_date),
        "end_date": str(h.end_date),
        "notes": h.notes,
    }


def _check_overlap(db: Session, start: date, end: date, exclude_id=None):
    q = db.query(Holiday).filter(Holiday.start_date <= end, Holiday.end_date >= start)
    if exclude_id:
        q = q.filter(Holiday.holiday_id != exclude_id)
    clash = q.first()
    if clash:
        raise HTTPException(
            status_code=400,
            detail=f"Overlaps with existing holiday '{clash.name}' ({clash.start_date} to {clash.end_date}).",
        )


def _finalized_months(db: Session, start: date, end: date) -> list:
    """Months touched by [start, end] that already have a finalized salary record."""
    months = []
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        months.append(date(y, m, 1))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    found = db.query(Salary.month).filter(Salary.month.in_(months), Salary.is_finalized == True).distinct().all()
    return sorted(r[0].strftime("%Y-%m") for r in found)


def _require_confirmation(db: Session, start: date, end: date, confirmed: bool):
    finalized = _finalized_months(db, start, end)
    if finalized and not confirmed:
        raise HTTPException(
            status_code=409,
            detail=f"FINALIZED_MONTH: Salary for {', '.join(finalized)} is already finalized. "
                   f"Finalized records will not change. Confirm to continue.",
        )


def _audit(db: Session, user: User, action: str, holiday_id, old, new, reason):
    db.add(AuditLog(
        performed_by=user.user_id,
        action=action,
        target_table="holidays",
        target_id=str(holiday_id),
        old_value=json.dumps(old) if old else None,
        new_value=json.dumps(new) if new else None,
        reason=reason,
    ))


@router.get("", response_model=list[HolidayOut])
def list_holidays(
    year: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin, RoleEnum.hod, RoleEnum.staff, RoleEnum.student)),
):
    q = db.query(Holiday)
    if year:
        q = q.filter(Holiday.start_date <= date(year, 12, 31), Holiday.end_date >= date(year, 1, 1))
    return q.order_by(Holiday.start_date.asc()).all()


@router.get("/today")
def today_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin, RoleEnum.hod, RoleEnum.staff, RoleEnum.student)),
):
    from app.services import calendar_service
    today = date.today()
    reason = calendar_service.off_day_reason(db, today)
    return {"date": str(today), "is_off_day": reason is not None, "reason": reason}


@router.post("", response_model=HolidayOut)
def add_holiday(
    data: HolidayCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    _check_overlap(db, data.start_date, data.end_date)
    _require_confirmation(db, data.start_date, data.end_date, data.confirm_finalized)

    h = Holiday(
        name=data.name, holiday_type=data.holiday_type,
        start_date=data.start_date, end_date=data.end_date,
        notes=data.notes, created_by=current_user.user_id,
    )
    db.add(h)
    db.flush()
    _audit(db, current_user, "holiday_added", h.holiday_id, None, _snapshot(h), h.name)
    db.commit()
    db.refresh(h)
    return h


@router.put("/{holiday_id}", response_model=HolidayOut)
def edit_holiday(
    holiday_id: str,
    data: HolidayUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    h = db.query(Holiday).filter(Holiday.holiday_id == holiday_id).first()
    if not h:
        raise HTTPException(status_code=404, detail="Holiday not found")

    old = _snapshot(h)
    _check_overlap(db, data.start_date, data.end_date, exclude_id=h.holiday_id)
    # check both the old and the new range for finalized months
    _require_confirmation(db, min(h.start_date, data.start_date), max(h.end_date, data.end_date), data.confirm_finalized)

    h.name = data.name
    h.holiday_type = data.holiday_type
    h.start_date = data.start_date
    h.end_date = data.end_date
    h.notes = data.notes
    h.updated_at = datetime.now(timezone.utc)
    _audit(db, current_user, "holiday_edited", h.holiday_id, old, _snapshot(h), h.name)
    db.commit()
    db.refresh(h)
    return h


@router.delete("/{holiday_id}")
def delete_holiday(
    holiday_id: str,
    confirm_finalized: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    h = db.query(Holiday).filter(Holiday.holiday_id == holiday_id).first()
    if not h:
        raise HTTPException(status_code=404, detail="Holiday not found")

    _require_confirmation(db, h.start_date, h.end_date, confirm_finalized)

    old = _snapshot(h)
    name = h.name
    _audit(db, current_user, "holiday_deleted", h.holiday_id, old, None, name)
    db.delete(h)
    db.commit()
    return {"message": f"Holiday '{name}' deleted"}


@router.get("/audit/history")
def holiday_audit(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.admin)),
):
    logs = (
        db.query(AuditLog, User.username)
        .outerjoin(User, User.user_id == AuditLog.performed_by)
        .filter(AuditLog.target_table == "holidays")
        .order_by(AuditLog.created_at.desc())
        .all()
    )
    return [
        {
            "audit_id": l.audit_id,
            "action": l.action,
            "performed_by": username,
            "holiday_name": l.reason,
            "old_value": json.loads(l.old_value) if l.old_value else None,
            "new_value": json.loads(l.new_value) if l.new_value else None,
            "created_at": l.created_at,
        }
        for l, username in logs
    ]
