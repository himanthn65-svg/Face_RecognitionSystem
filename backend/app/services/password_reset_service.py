
import hashlib
from datetime import datetime, timedelta, timezone

from jose import jwt, JWTError
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.config import settings
from app.models.user import User, RoleEnum
from app.models.password_reset_token import PasswordResetToken
from app.utils.security import create_password_reset_token, hash_password
from app.services.email_service import send_password_reset_email


RESET_TOKEN_EXPIRY_MINUTES = 15


def hash_reset_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def request_password_reset(db: Session, email: str):

    user = db.query(User).filter(User.email == email).first()

    # Admin accounts are excluded from password recovery.
    if not user or user.role == RoleEnum.admin:
        return

    token = create_password_reset_token(email)

    reset_token = PasswordResetToken(
        user_id=user.user_id,
        token_hash=hash_reset_token(token),
        expires_at=(
            datetime.now(timezone.utc)
            + timedelta(minutes=RESET_TOKEN_EXPIRY_MINUTES)
        )
    )

    # Invalidate previous unused reset tokens for this account.
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.user_id,
        PasswordResetToken.used_at.is_(None)
    ).delete(synchronize_session=False)

    db.add(reset_token)

    try:
        db.commit()
        db.refresh(reset_token)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to process password reset request."
        )

    # Updated frontend path to match your Live Server folder structure.
    reset_link = (
        f"http://127.0.0.1:5500/frontend/reset-password.html?token={token}"
    )

    try:
        send_password_reset_email(user.email, reset_link)

    except Exception:
        db.delete(reset_token)
        db.commit()

        raise HTTPException(
            status_code=500,
            detail="Unable to send password reset email. Please try again."
        )


def reset_user_password(db: Session, token: str, new_password: str):

    # Verify JWT signature, expiry and purpose.
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )

    except JWTError:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired password reset link."
        )

    if payload.get("purpose") != "password_reset":
        raise HTTPException(
            status_code=400,
            detail="Invalid password reset token."
        )

    email = payload.get("sub")

    if not email:
        raise HTTPException(
            status_code=400,
            detail="Invalid password reset token."
        )

    # Find the matching unused token in PostgreSQL.
    stored_token = db.query(PasswordResetToken).filter(
        PasswordResetToken.token_hash == hash_reset_token(token),
        PasswordResetToken.used_at.is_(None)
    ).with_for_update().first()

    if not stored_token:
        raise HTTPException(
            status_code=400,
            detail="Invalid or already used password reset link."
        )

    # Check database expiry as an additional safeguard.
    if stored_token.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=400,
            detail="Password reset link has expired."
        )

    user = db.query(User).filter(
        User.user_id == stored_token.user_id,
        User.email == email
    ).first()

    if not user or user.role == RoleEnum.admin:
        raise HTTPException(
            status_code=400,
            detail="Invalid password reset request."
        )

    try:
        # Update password using the existing bcrypt hashing function.
        user.password_hash = hash_password(new_password)

        # Mark the reset token as used.
        stored_token.used_at = datetime.now(timezone.utc)

        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to reset password. Please try again."
        )

    return {
        "message": "Password reset successfully."
    }
