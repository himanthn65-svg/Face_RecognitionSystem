import threading
from datetime import datetime, timedelta
from fastapi import HTTPException

_lock = threading.Lock()
_attempts = {}


def check_rate_limit(key: str):
    now = datetime.utcnow()
    with _lock:
        entry = _attempts.get(key)
        if entry and entry["blocked_until"]:
            if now < entry["blocked_until"]:
                remaining = int((entry["blocked_until"] - now).total_seconds())
                raise HTTPException(status_code=429, detail=f"Too many attempts. Please try again in {remaining} seconds.")
            else:
                _attempts[key] = {"count": 0, "blocked_until": None}


def record_failure(key: str, max_attempts: int, lockout_minutes: int):
    now = datetime.utcnow()
    with _lock:
        entry = _attempts.setdefault(key, {"count": 0, "blocked_until": None})
        entry["count"] += 1
        if entry["count"] >= max_attempts:
            entry["blocked_until"] = now + timedelta(minutes=lockout_minutes)
            raise HTTPException(status_code=429, detail=f"Too many failed attempts. Please try again in {lockout_minutes} minutes.")


def reset(key: str):
    with _lock:
        _attempts.pop(key, None)