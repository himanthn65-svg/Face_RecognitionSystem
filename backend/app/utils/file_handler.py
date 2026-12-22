import os
from fastapi import UploadFile, HTTPException

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROFILE_PHOTOS_DIR = os.path.join(BASE_DIR, "uploads", "profile_photos")
os.makedirs(PROFILE_PHOTOS_DIR, exist_ok=True)

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/jpg", "image/png"}
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024


def save_profile_photo(file: UploadFile, user_id: str) -> str:
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="Only JPG and PNG images are allowed.")

    contents = file.file.read()
    if len(contents) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=400, detail="Image must be smaller than 5MB.")
    if len(contents) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    extension = ".jpg" if file.content_type in ("image/jpeg", "image/jpg") else ".png"

    for ext in (".jpg", ".png"):
        old_path = os.path.join(PROFILE_PHOTOS_DIR, f"{user_id}{ext}")
        if os.path.exists(old_path):
            os.remove(old_path)

    filename = f"{user_id}{extension}"
    save_path = os.path.join(PROFILE_PHOTOS_DIR, filename)
    with open(save_path, "wb") as f:
        f.write(contents)

    return f"/uploads/profile_photos/{filename}"