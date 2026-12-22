import uuid
import enum
from sqlalchemy import Column, Enum, TIMESTAMP, ForeignKey, DECIMAL, Boolean, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class DepartmentEnum(str, enum.Enum):
    BCA = "BCA"
    BBA = "BBA"
    BCom = "B.Com"
    BZC = "BZC"
    BSC = "BSC"


class DesignationEnum(str, enum.Enum):
    Senior = "Senior"
    Junior = "Junior"
    HOD = "HOD"


class Staff(Base):
    __tablename__ = "staff"

    staff_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, unique=True)

    department = Column(Enum(DepartmentEnum), nullable=False)
    designation = Column(Enum(DesignationEnum), nullable=False)

    base_salary = Column(DECIMAL(12, 2), nullable=False)
    salary_registration_date = Column(TIMESTAMP(timezone=True), server_default=func.now())
    is_salary_locked = Column(Boolean, default=True)
    working_days_per_month = Column(Integer, default=22)

    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    user = relationship("User", back_populates="staff_profile")