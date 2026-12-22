from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, field_validator, model_validator

HolidayType = Literal["Festival", "Local", "Emergency", "Government", "Other"]


class HolidayCreate(BaseModel):
    name: str
    holiday_type: HolidayType
    start_date: date
    end_date: date
    notes: str | None = None
    confirm_finalized: bool = False  # admin confirms after the finalized-month warning

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("Holiday name is required")
        if len(v) > 150:
            raise ValueError("Holiday name is too long (max 150 characters)")
        return v

    @model_validator(mode="after")
    def dates_in_order(self):
        if self.end_date < self.start_date:
            raise ValueError("End date cannot be before start date")
        return self


class HolidayUpdate(HolidayCreate):
    pass


class HolidayOut(BaseModel):
    holiday_id: UUID
    name: str
    holiday_type: str
    start_date: date
    end_date: date
    notes: str | None = None
    created_by: UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    class Config:
        from_attributes = True
