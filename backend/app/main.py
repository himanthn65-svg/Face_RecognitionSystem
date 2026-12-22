import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.routers import auth, admin, hod, staff, student, attendance, profile, holidays, salary_admin, low_attendance, password_reset
from app.config import settings
app = FastAPI(title="Face Recognition Staff & Student Management System")

ALLOWED_ORIGINS = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-Permitted-Cross-Domain-Policies"] = "none"

    return response
UPLOADS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uploads")
os.makedirs(UPLOADS_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")

app.include_router(auth.router)
app.include_router(password_reset.router)
app.include_router(profile.router)
app.include_router(admin.router)
app.include_router(hod.router)
app.include_router(staff.router)
app.include_router(student.router)
app.include_router(attendance.router)
app.include_router(holidays.router)
app.include_router(salary_admin.router)
app.include_router(low_attendance.router)


@app.get("/")
def root():
    return {"message": "Face Recognition Staff & Student Management System API"}