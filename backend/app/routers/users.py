from fastapi import APIRouter, Depends, status
from .. import models, schemas
from ..database import get_db
from ..security import get_current_user, Session

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=schemas.UserResponse)
def read_current_user(current_user: models.User = Depends(get_current_user)):
    return current_user

@router.post("/device-token", status_code=status.HTTP_204_NO_CONTENT)
def register_device_token(
    payload: schemas.DeviceTokenRegister,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    existing = db.query(models.DeviceToken).filter(models.DeviceToken.fcm_token == payload.fcm_token).first()
    if existing:
        existing.user_id = current_user.id  # same device, possibly a different logged-in user now
    else:
        db.add(models.DeviceToken(user_id=current_user.id, fcm_token=payload.fcm_token))
    db.commit()
    return None