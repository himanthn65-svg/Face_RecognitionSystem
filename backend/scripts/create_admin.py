import sys
import os
import getpass

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal
from app.services import auth_service
from app.schemas.user_schema import UserRegisterBase
from pydantic import ValidationError


def main():
    print("=== Create Admin Account ===")
    username = input("Username: ").strip()
    email = input("Email: ").strip()
    password = getpass.getpass("Password (min 7 chars): ")
    confirm_password = getpass.getpass("Confirm password: ")

    try:
        data = UserRegisterBase(username=username, email=email, password=password, confirm_password=confirm_password)
    except ValidationError as e:
        print("\nValidation failed:")
        print(e)
        sys.exit(1)

    db = SessionLocal()
    try:
        user = auth_service.register_admin(db, data)
        print(f"\nAdmin created successfully.")
        print(f"user_id: {user.user_id}")
        print(f"username: {user.username}")
    except Exception as e:
        print(f"\nFailed to create admin: {e}")
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()