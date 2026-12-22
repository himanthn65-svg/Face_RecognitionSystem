from pydantic import BaseModel
from uuid import UUID
from decimal import Decimal
from datetime import date, datetime


class SalaryOut(BaseModel):
    salary_id: UUID
    staff_id: UUID
    month: date
    base_salary: Decimal
    working_days: int
    days_present: int
    days_absent: int
    attendance_percentage: Decimal
    calculated_salary: Decimal
    total_salary: Decimal
    is_finalized: bool
    finalized_at: datetime | None

    class Config:
        from_attributes = True