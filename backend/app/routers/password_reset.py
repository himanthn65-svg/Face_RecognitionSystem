
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.password_reset_schema import (
    ForgotPasswordRequest,
    ResetPasswordRequest,
)
from app.services.password_reset_service import (
    request_password_reset,
    reset_user_password,
)

router = APIRouter(prefix="/auth", tags=["Password Reset"])


@router.post("/forgot-password")
def forgot_password(
    data: ForgotPasswordRequest,
    db: Session = Depends(get_db),
):
    request_password_reset(db, data.email)

    return {
        "message": "If the email is registered, a password reset link has been sent."
    }


@router.post("/reset-password")
def reset_password(
    data: ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    return reset_user_password(
        db,
        data.token,
        data.new_password,
    )
