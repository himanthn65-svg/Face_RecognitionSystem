
import uuid
import enum
from sqlalchemy import Column, String, Enum, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class RoleEnum(str, enum.Enum):
    admin = "admin"
    hod = "hod"
    staff = "staff"
    student = "student"


class User(Base):
    __tablename__ = "users"

    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String, unique=True, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)

    # Google OpenID Connect identity
    google_sub = Column(String(255), unique=True, nullable=True)

    role = Column(Enum(RoleEnum), nullable=False)
    bio = Column(String, nullable=True)
    profile_photo_path = Column(String(255), nullable=True)

    is_face_registered = Column(String(10), default="false")
    face_photo_front_path = Column(String(255), nullable=True)
    face_photo_left_path = Column(String(255), nullable=True)
    face_photo_right_path = Column(String(255), nullable=True)
    face_embedding = Column(String, nullable=True)
    face_registered_at = Column(TIMESTAMP(timezone=True), nullable=True)

    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    staff_profile = relationship("Staff", back_populates="user", uselist=False)
    student_profile = relationship("Student", back_populates="user", uselist=False)
    hod_profile = relationship("HOD", back_populates="user", uselist=False)
