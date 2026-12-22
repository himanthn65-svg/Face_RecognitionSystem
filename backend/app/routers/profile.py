from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.utils import file_handler

router = APIRouter(prefix="/profile", tags=["Profile"])


@router.post("/photo")
def upload_profile_photo(file: UploadFile = File(...), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    photo_path = file_handler.save_profile_photo(file, str(current_user.user_id))
    current_user.profile_photo_path = photo_path
    db.commit()
    db.refresh(current_user)
    return {"message": "Profile photo updated successfully", "profile_photo_path": current_user.profile_photo_path}


@router.delete("/photo")
def remove_profile_photo(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    current_user.profile_photo_path = None
    db.commit()
    return {"message": "Profile photo removed"}