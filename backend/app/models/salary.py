import uuid
from sqlalchemy import Column, Date, TIMESTAMP, ForeignKey, DECIMAL, Integer, Boolean
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base


class Salary(Base):
    __tablename__ = "salary"

    salary_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    staff_id = Column(UUID(as_uuid=True), ForeignKey("staff.staff_id"), nullable=False)
    month = Column(Date, nullable=False)
    base_salary = Column(DECIMAL(12, 2), nullable=False)
    working_days = Column(Integer, nullable=False)
    days_present = Column(Integer, nullable=False)
    days_absent = Column(Integer, nullable=False)
    attendance_ratio = Column(DECIMAL(5, 4))
    attendance_percentage = Column(DECIMAL(5, 2))
    calculated_salary = Column(DECIMAL(12, 2))
    total_salary = Column(DECIMAL(12, 2))
    is_finalized = Column(Boolean, default=False)
    finalized_at = Column(TIMESTAMP(timezone=True), nullable=True)