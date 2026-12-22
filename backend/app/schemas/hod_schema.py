from pydantic import BaseModel, field_validator
from uuid import UUID
from decimal import Decimal
from app.schemas.user_schema import UserRegisterBase
from app.models.staff import DepartmentEnum


class HODRegister(UserRegisterBase):
    department: DepartmentEnum
    base_salary: Decimal

    @field_validator("base_salary")
    @classmethod
    def validate_base_salary(cls, v):
        if v < 1000:
            raise ValueError("Base salary must be at least ₹1,000")
        if v > 100000:
            raise ValueError("Base salary cannot exceed ₹1,00,000")
        return v


class HODOut(BaseModel):
    hod_id: UUID
    user_id: UUID
    department: DepartmentEnum
    base_salary: Decimal

    class Config:
        from_attributes = True