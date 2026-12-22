from pydantic import BaseModel
from uuid import UUID
from app.schemas.user_schema import UserRegisterBase
from app.models.staff import DepartmentEnum


class StudentRegister(UserRegisterBase):
    department: DepartmentEnum


class StudentOut(BaseModel):
    student_id: UUID
    user_id: UUID
    department: DepartmentEnum

    class Config:
        from_attributes = True