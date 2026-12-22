
import re
import secrets

from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from google.auth.transport.requests import Request
from google.oauth2 import id_token

from app.config import settings
from app.models.user import User, RoleEnum
from app.models.student import Student
from app.models.staff import Staff
from app.utils.security import hash_password, create_access_token


def verify_google_credential(credential: str) -> dict:
    """Verify Google's ID token and return trusted identity claims."""

    try:
        payload = id_token.verify_oauth2_token(
            credential,
            Request(),
            settings.GOOGLE_CLIENT_ID
        )

        if not payload.get("sub"):
            raise ValueError("Missing Google subject")

        if payload.get("email_verified") is not True:
            raise ValueError("Google email is not verified")

        if not payload.get("email"):
            raise ValueError("Google email is missing")

        return payload

    except Exception as exc:
        print(f"GOOGLE AUTH ERROR: {type(exc).__name__}: {exc}")
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired Google authentication. Please try again."
    )


def generate_username(db: Session, email: str) -> str:
    """Generate an available username from the Google email."""

    email_prefix = email.split("@")[0]

    base_username = re.sub(
        r"[^a-zA-Z0-9_]",
        "",
        email_prefix
    ).lower()

    if len(base_username) < 3:
        base_username = "user_" + base_username

    base_username = base_username[:40]

    username = base_username
    counter = 1

    while db.query(User).filter(
        User.username == username
    ).first():
        username = f"{base_username[:40]}{counter}"
        counter += 1

    return username


def get_google_profile(db: Session, credential: str) -> dict:
    """Return verified Google information for the registration form."""

    google_data = verify_google_credential(credential)

    email = google_data["email"].lower()

    existing_google_user = db.query(User).filter(
        User.google_sub == google_data["sub"]
    ).first()

    if existing_google_user:
        raise HTTPException(
            status_code=409,
            detail="Google account already registered. Please sign in."
        )

    existing_email = db.query(User).filter(
        User.email == email
    ).first()

    if existing_email:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists. Please use your existing login."
        )

    return {
        "email": email,
        "name": google_data.get("name", ""),
        "suggested_username": generate_username(db, email)
    }


def _register_google_user(
    db: Session,
    credential: str,
    username: str,
    role: RoleEnum,
    department,
    designation=None,
    base_salary=None
):
    google_data = verify_google_credential(credential)

    email = google_data["email"].lower()
    google_sub = google_data["sub"]

    existing_user = db.query(User).filter(
        (User.email == email) |
        (User.google_sub == google_sub) |
        (User.username == username)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email, Google account, or username already exists."
        )

    new_user = User(
        username=username,
        email=email,
        google_sub=google_sub,
        password_hash=hash_password(secrets.token_urlsafe(32)),
        role=role
    )

    try:
        db.add(new_user)
        db.flush()

        if role == RoleEnum.student:
            profile = Student(
                user_id=new_user.user_id,
                department=department
            )
            db.add(profile)

        elif role == RoleEnum.staff:
            profile = Staff(
                user_id=new_user.user_id,
                department=department,
                designation=designation,
                base_salary=base_salary
            )
            db.add(profile)

        db.commit()
        db.refresh(new_user)

        return new_user

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Account details already exist. Please try another username."
        )

    except Exception:
        db.rollback()
        raise


def register_google_student(db: Session, data):
    return _register_google_user(
        db=db,
        credential=data.credential,
        username=data.username,
        role=RoleEnum.student,
        department=data.department
    )


def register_google_staff(db: Session, data):
    return _register_google_user(
        db=db,
        credential=data.credential,
        username=data.username,
        role=RoleEnum.staff,
        department=data.department,
        designation=data.designation,
        base_salary=data.base_salary
    )


def google_login(db: Session, credential: str):
    google_data = verify_google_credential(credential)

    user = db.query(User).filter(
        User.google_sub == google_data["sub"]
    ).first()

    if not user:
        existing_email = db.query(User).filter(
            User.email == google_data["email"].lower()
        ).first()

        if existing_email:
            raise HTTPException(
                status_code=409,
                detail="This email belongs to an existing account. Please use your existing login."
            )

        raise HTTPException(
            status_code=404,
            detail="Google account is not registered. Please register first."
        )

    access_token = create_access_token(
        data={
            "sub": str(user.user_id),
            "role": user.role.value
        }
    )

    return access_token, user
