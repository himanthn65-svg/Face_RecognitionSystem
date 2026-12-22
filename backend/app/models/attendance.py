import uuid
import enum
from sqlalchemy import Column, Date, TIMESTAMP, ForeignKey, Enum, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.database import Base


class AttendanceStatusEnum(str, enum.Enum):
    present = "present"
    absent = "absent"


class Attendance(Base):
    __tablename__ = "attendance"

    attendance_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    attendance_date = Column(Date, nullable=False)
    check_in_time = Column(TIMESTAMP(timezone=True), nullable=True)
    status = Column(Enum(AttendanceStatusEnum), nullable=False)
    marked_via = Column(String(50), nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())