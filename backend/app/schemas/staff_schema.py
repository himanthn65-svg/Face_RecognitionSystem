from pydantic import BaseModel, field_validator
from uuid import UUID
from decimal import Decimal
from app.schemas.user_schema import UserRegisterBase
from app.models.staff import DepartmentEnum, DesignationEnum


class StaffRegister(UserRegisterBase):
    department: DepartmentEnum
    designation: DesignationEnum
    base_salary: Decimal

    @field_validator("base_salary")
    @classmethod
    def validate_base_salary(cls, v):
        if v < 1000:
            raise ValueError("Base salary must be at least ₹1,000")
        if v > 100000:
            raise ValueError("Base salary cannot exceed ₹1,00,000")
        return v


class StaffBaseSalaryUpdate(BaseModel):
    new_base_salary: Decimal
    reason: str


class StaffOut(BaseModel):
    staff_id: UUID
    user_id: UUID
    department: DepartmentEnum
    designation: DesignationEnum
    base_salary: Decimal

    class Config:
        from_attributes = True