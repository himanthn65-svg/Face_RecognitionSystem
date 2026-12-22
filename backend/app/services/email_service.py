
import smtplib
from email.message import EmailMessage

from app.config import settings


def send_password_reset_email(to_email: str, reset_link: str):
    message = EmailMessage()

    message["Subject"] = "Reset Your FRS Account Password"
    message["From"] = settings.SMTP_FROM
    message["To"] = to_email

    message.set_content(
        f"""
Hello,

We received a request to reset your Face Recognition System account password.

Click the link below to reset your password:

{reset_link}

If you did not request this password reset, you can ignore this email.

For your security, do not share this link with anyone.

Regards,
Face Recognition System
"""
    )

    try:
        with smtplib.SMTP(
            settings.SMTP_HOST,
            settings.SMTP_PORT,
            timeout=15
        ) as server:
            server.starttls()
            server.login(
                settings.SMTP_USERNAME,
                settings.SMTP_PASSWORD
            )
            server.send_message(message)

    except Exception as error:
        raise RuntimeError("Unable to send password reset email") from error
