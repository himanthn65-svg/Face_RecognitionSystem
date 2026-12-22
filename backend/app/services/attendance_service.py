import json
import numpy as np
import cv2
from datetime import date, datetime, timezone
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.user import User
from app.models.attendance import Attendance, AttendanceStatusEnum
from app.services import face_service, calendar_service
from app.utils import rate_limiter

# OLD single-photo check: no route uses this any more. The live one is mark_attendance_live below.
def verify_face_for_current_user(user: User, image_bytes: bytes) -> float:
    if not user.face_embedding:
        raise HTTPException(status_code=400, detail="Face not registered for this account.")

    rate_limiter.check_rate_limit(f"attendance:{user.user_id}")

    np_arr = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(status_code=400, detail="Invalid image file")

    face = face_service.detect_face(image)
    if face is None:
        raise HTTPException(status_code=400, detail="No face detected. Please try again with clear lighting.")

    new_embedding = face_service.generate_embedding(face)

    stored_data = json.loads(user.face_embedding)
    if isinstance(stored_data[0], list):
        stored_embeddings = [np.array(vec) for vec in stored_data]
    else:
        stored_embeddings = [np.array(stored_data)]

    best_score = 0.0
    for stored in stored_embeddings:
        score = np.dot(stored, new_embedding) / (np.linalg.norm(stored) * np.linalg.norm(new_embedding))
        if score > best_score:
            best_score = score

    if best_score < 0.75:
        rate_limiter.record_failure(f"attendance:{user.user_id}", max_attempts=15, lockout_minutes=5)
        raise HTTPException(status_code=404, detail="Face does not match your registered account. Please try again with clear lighting.")

    rate_limiter.reset(f"attendance:{user.user_id}")
    return best_score


def mark_attendance(db: Session, image_bytes: bytes, user: User):
    today = date.today()

    # Block marking on Sundays and holidays (checked before any face processing)
    off_reason = calendar_service.off_day_reason(db, today)
    if off_reason:
        if off_reason == "Sunday":
            detail = "Today is Sunday. Attendance is not needed."
        else:
            detail = f"Today is a holiday ({off_reason}). Attendance is not needed."
        raise HTTPException(status_code=400, detail=detail)

    confidence = verify_face_for_current_user(user, image_bytes)

    existing = db.query(Attendance).filter(
        Attendance.user_id == user.user_id, Attendance.attendance_date == today,
    ).first()

    if existing:
        return {
            "message": "Attendance already marked for today",
            "user_id": str(user.user_id), "username": user.username,
            "attendance_date": str(today), "check_in_time": str(existing.check_in_time),
        }

    new_attendance = Attendance(
        user_id=user.user_id, attendance_date=today,
        check_in_time=datetime.now(timezone.utc),
        status=AttendanceStatusEnum.present, marked_via="face_recognition",
    )
    db.add(new_attendance)
    db.commit()
    db.refresh(new_attendance)

    return {
        "message": "Attendance marked successfully",
        "user_id": str(user.user_id), "username": user.username,
        "attendance_date": str(today), "check_in_time": str(new_attendance.check_in_time),
        "confidence": round(float(confidence), 4),
    }


# ===================== LIVE (BLINK) ATTENDANCE =====================
MEAN_THRESHOLD = 0.68         # average score of the eyes-open frames must reach this
FRAME_FLOOR = 0.55            # no single frame may be below this (any frame, open or closed)
MIN_FRAMES = 6
MAX_FRAMES = 12
MIN_OPEN_FRAMES = 3

_eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_eye.xml")


def _stored_embeddings(user: User):
    stored = json.loads(user.face_embedding)
    if isinstance(stored[0], list):
        return [np.array(v) for v in stored]
    return [np.array(stored)]


def _best_score(stored_list, embedding) -> float:
    best = 0.0
    for s in stored_list:
        score = float(np.dot(s, embedding) / (np.linalg.norm(s) * np.linalg.norm(embedding)))
        best = max(best, score)
    return best


def _eyes_open(face_bgr) -> bool:
    face = cv2.resize(face_bgr, (200, 200))
    gray = cv2.equalizeHist(cv2.cvtColor(face, cv2.COLOR_BGR2GRAY))
    region = gray[20:110, :]  # upper part of the face, where the eyes are
    eyes = _eye_cascade.detectMultiScale(region, scaleFactor=1.1, minNeighbors=4, minSize=(22, 22))
    return len(eyes) >= 1


def _blink_detected(open_flags: list) -> bool:
    """Needs eyes open, then closed, then open again."""
    for i, is_open in enumerate(open_flags):
        if not is_open:
            before = sum(1 for x in open_flags[:i] if x)
            after = sum(1 for x in open_flags[i + 1:] if x)
            if before >= 2 and after >= 1:
                return True
    return False


def mark_attendance_live(db: Session, frames: list, user: User):
    today = date.today()

    off_reason = calendar_service.off_day_reason(db, today)
    if off_reason:
        if off_reason == "Sunday":
            detail = "Today is Sunday. Attendance is not needed."
        else:
            detail = f"Today is a holiday ({off_reason}). Attendance is not needed."
        raise HTTPException(status_code=400, detail=detail)

    existing = db.query(Attendance).filter(
        Attendance.user_id == user.user_id, Attendance.attendance_date == today,
    ).first()
    if existing:
        return {
            "message": "Attendance already marked for today", "already_marked": True,
            "attendance_date": str(today), "check_in_time": str(existing.check_in_time),
        }

    if not user.face_embedding:
        raise HTTPException(status_code=400, detail="Face not registered for this account.")
    if not (MIN_FRAMES <= len(frames) <= MAX_FRAMES):
        raise HTTPException(status_code=400, detail="Invalid capture. Please try again.")

    key = f"attendance:{user.user_id}"
    rate_limiter.check_rate_limit(key)

    def fail(status: int, detail: str):
        rate_limiter.record_failure(key, max_attempts=15, lockout_minutes=5)
        raise HTTPException(status_code=status, detail=detail)

    stored = _stored_embeddings(user)
    scores, open_flags = [], []

    for data in frames:
        image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            fail(400, "Invalid image in capture. Please try again.")
        face = face_service.detect_face(image)
        if face is None:
            fail(400, "Face not clearly visible. Look at the camera in good lighting and try again.")
        scores.append(_best_score(stored, face_service.generate_embedding(face)))
        open_flags.append(_eyes_open(face))

    # printed in the server terminal so the thresholds can be tuned
    print(f"[live-attendance] user={user.username} scores={[round(s, 2) for s in scores]} eyes_open={open_flags}")

    open_scores = [s for s, o in zip(scores, open_flags) if o]
    mean_open = sum(open_scores) / len(open_scores) if open_scores else 0.0
    print(f"[live-attendance] mean_open={mean_open:.3f} min={min(scores):.3f}")

    if not open_scores or mean_open < MEAN_THRESHOLD or min(scores) < FRAME_FLOOR:
        fail(404, "Face does not match your registered account. Please try again with clear lighting.")

    if sum(open_flags) < MIN_OPEN_FRAMES:
        fail(400, "Eyes not clearly visible. Look at the camera in good lighting and try again.")

    rate_limiter.reset(key)

    new_attendance = Attendance(
        user_id=user.user_id, attendance_date=today,
        check_in_time=datetime.now(timezone.utc),
        status=AttendanceStatusEnum.present, marked_via="face_recognition_blink",
    )
    db.add(new_attendance)
    db.commit()
    db.refresh(new_attendance)

    return {
        "message": "Attendance marked successfully", "already_marked": False,
        "user_id": str(user.user_id), "username": user.username,
        "attendance_date": str(today), "check_in_time": str(new_attendance.check_in_time),
    }