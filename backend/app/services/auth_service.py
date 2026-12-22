import json
from sqlalchemy.orm import Session
from fastapi import HTTPException, status, UploadFile

from app.models.user import User, RoleEnum
from app.models.staff import Staff
from app.models.student import Student
from app.models.hod import HOD
from app.utils.security import hash_password, verify_password, create_access_token
from app.schemas.staff_schema import StaffRegister
from app.schemas.student_schema import StudentRegister
from app.schemas.hod_schema import HODRegister
from app.schemas.user_schema import UserRegisterBase, UserLogin
from app.services import face_service
from app.utils import rate_limiter


def check_username_email_unique(db: Session, username: str, email: str):
    existing_user = db.query(User).filter(
        (User.username == username) | (User.email == email)
    ).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username or email already exists")


def register_admin(db: Session, data: UserRegisterBase):
    check_username_email_unique(db, data.username, data.email)
    new_user = User(
        username=data.username, email=data.email,
        password_hash=hash_password(data.password), role=RoleEnum.admin,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


def register_staff(db: Session, data: StaffRegister):
    check_username_email_unique(db, data.username, data.email)
    new_user = User(
        username=data.username, email=data.email,
        password_hash=hash_password(data.password), role=RoleEnum.staff,
    )
    db.add(new_user)
    db.flush()

    new_staff = Staff(
        user_id=new_user.user_id, department=data.department,
        designation=data.designation, base_salary=data.base_salary,
    )
    db.add(new_staff)
    db.commit()
    db.refresh(new_user)
    db.refresh(new_staff)
    return new_user, new_staff


def register_student(db: Session, data: StudentRegister):
    check_username_email_unique(db, data.username, data.email)
    new_user = User(
        username=data.username, email=data.email,
        password_hash=hash_password(data.password), role=RoleEnum.student,
    )
    db.add(new_user)
    db.flush()

    new_student = Student(user_id=new_user.user_id, department=data.department)
    db.add(new_student)
    db.commit()
    db.refresh(new_user)
    db.refresh(new_student)
    return new_user, new_student


def register_hod(db: Session, data: HODRegister):
    check_username_email_unique(db, data.username, data.email)
    new_user = User(
        username=data.username, email=data.email,
        password_hash=hash_password(data.password), role=RoleEnum.hod,
    )
    db.add(new_user)
    db.flush()

    new_hod = HOD(
        user_id=new_user.user_id, department=data.department, base_salary=data.base_salary,
    )
    db.add(new_hod)
    db.commit()
    db.refresh(new_user)
    db.refresh(new_hod)
    return new_user, new_hod


def register_face(db: Session, user_id: str, front: UploadFile, left: UploadFile, right: UploadFile):
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.is_face_registered == "true":
        raise HTTPException(status_code=400, detail="Face already registered for this account")

    photos = {"front": front, "left": left, "right": right}
    embeddings = []
    saved_paths = {}

    for angle, photo in photos.items():
        image_bytes = photo.file.read()
        relative_path, embedding = face_service.process_registration_photo(image_bytes, user_id, angle)
        saved_paths[angle] = relative_path
        embeddings.append(embedding)

    user.face_photo_front_path = saved_paths["front"]
    user.face_photo_left_path = saved_paths["left"]
    user.face_photo_right_path = saved_paths["right"]
    user.face_embedding = json.dumps([e.tolist() for e in embeddings])
    user.is_face_registered = "true"

    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, credentials: UserLogin):
    rate_limiter.check_rate_limit(f"login:{credentials.username}")

    user = db.query(User).filter(User.username == credentials.username).first()
    if not user or not verify_password(credentials.password, user.password_hash):
        rate_limiter.record_failure(f"login:{credentials.username}", max_attempts=5, lockout_minutes=5)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

    rate_limiter.reset(f"login:{credentials.username}")
    access_token = create_access_token(data={"sub": str(user.user_id), "role": user.role.value})
    return access_token, user