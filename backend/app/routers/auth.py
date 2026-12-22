
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.services import auth_service, google_auth_service

from app.schemas.user_schema import UserLogin, Token
from app.schemas.staff_schema import StaffRegister
from app.schemas.student_schema import StudentRegister
from app.schemas.hod_schema import HODRegister

from app.schemas.google_auth_schema import (
    GoogleLoginRequest,
    GoogleStudentRegister,
    GoogleStaffRegister,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


# Face upload security
MAX_FACE_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MB
ALLOWED_FACE_TYPES = {"image/jpeg", "image/png"}


# ==========================================
# EXISTING NORMAL REGISTRATION
# ==========================================

@router.post("/register/staff")
def register_staff(data: StaffRegister, db: Session = Depends(get_db)):
    user, staff = auth_service.register_staff(db, data)
    return {
        "message": "Staff registered successfully",
        "user_id": user.user_id,
        "staff_id": staff.staff_id
    }


@router.post("/register/student")
def register_student(data: StudentRegister, db: Session = Depends(get_db)):
    user, student = auth_service.register_student(db, data)
    return {
        "message": "Student registered successfully",
        "user_id": user.user_id,
        "student_id": student.student_id
    }


@router.post("/register/hod")
def register_hod(data: HODRegister, db: Session = Depends(get_db)):
    user, hod = auth_service.register_hod(db, data)
    return {
        "message": "HOD registered successfully",
        "user_id": user.user_id,
        "hod_id": hod.hod_id
    }


# ==========================================
# EXISTING FACE REGISTRATION
# ==========================================

@router.post("/register/face")
def register_face(
    user_id: str,
    front: UploadFile = File(...),
    left: UploadFile = File(...),
    right: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    photos = {
        "front": front,
        "left": left,
        "right": right
    }

    # Validate all three images before processing
    for angle, photo in photos.items():

        if photo.content_type not in ALLOWED_FACE_TYPES:
            raise HTTPException(
                status_code=400,
                detail=f"{angle} image must be JPEG or PNG"
            )

        photo.file.seek(0, 2)
        file_size = photo.file.tell()
        photo.file.seek(0)

        if file_size == 0:
            raise HTTPException(
                status_code=400,
                detail=f"{angle} image cannot be empty"
            )

        if file_size > MAX_FACE_IMAGE_SIZE:
            raise HTTPException(
                status_code=413,
                detail=f"{angle} image exceeds the 5 MB limit"
            )

    user = auth_service.register_face(
        db, user_id, front, left, right
    )

    return {
        "message": "Face registered successfully",
        "user_id": user.user_id
    }


# ==========================================
# EXISTING PASSWORD LOGIN
# ==========================================

@router.post("/login", response_model=Token)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    access_token, user = auth_service.authenticate_user(db, credentials)

    return Token(
        access_token=access_token,
        role=user.role,
        user_id=user.user_id
    )


# ==========================================
# GOOGLE AUTHENTICATION
# ==========================================

# Get verified Google profile and suggested username
@router.post("/google/profile")
def google_profile(
    data: GoogleLoginRequest,
    db: Session = Depends(get_db)
):
    return google_auth_service.get_google_profile(
        db,
        data.credential
    )


# Google Student Registration
@router.post("/google/register/student")
def google_register_student(
    data: GoogleStudentRegister,
    db: Session = Depends(get_db)
):
    user = google_auth_service.register_google_student(db, data)

    return {
        "message": "Google Student registration successful",
        "user_id": user.user_id,
        "role": user.role
    }


# Google Staff Registration
@router.post("/google/register/staff")
def google_register_staff(
    data: GoogleStaffRegister,
    db: Session = Depends(get_db)
):
    user = google_auth_service.register_google_staff(db, data)

    return {
        "message": "Google Staff registration successful",
        "user_id": user.user_id,
        "role": user.role
    }


# Google Login
@router.post("/google/login", response_model=Token)
def google_login(
    data: GoogleLoginRequest,
    db: Session = Depends(get_db)
):
    access_token, user = google_auth_service.google_login(
        db,
        data.credential
    )

    return Token(
        access_token=access_token,
        role=user.role,
        user_id=user.user_id
    )
