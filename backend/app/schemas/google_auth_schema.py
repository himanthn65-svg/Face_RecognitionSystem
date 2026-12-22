
from pydantic import BaseModel, Field
from decimal import Decimal

from app.models.staff import DepartmentEnum, DesignationEnum


class GoogleLoginRequest(BaseModel):
    credential: str


class GoogleStudentRegister(BaseModel):
    credential: str
    username: str = Field(min_length=3, max_length=50)
    department: DepartmentEnum


class GoogleStaffRegister(BaseModel):
    credential: str
    username: str = Field(min_length=3, max_length=50)
    department: DepartmentEnum
    designation: DesignationEnum
    base_salary: Decimal = Field(ge=1000, le=100000)
