import uuid
from sqlalchemy import Column, TIMESTAMP, ForeignKey, Enum, DECIMAL, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base
from app.models.staff import DepartmentEnum


class HOD(Base):
    __tablename__ = "hods"

    hod_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, unique=True)
    department = Column(Enum(DepartmentEnum), nullable=False)
    base_salary = Column(DECIMAL(12, 2), nullable=False, default=0)
    working_days_per_month = Column(Integer, nullable=False, default=22)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    user = relationship("User", back_populates="hod_profile")