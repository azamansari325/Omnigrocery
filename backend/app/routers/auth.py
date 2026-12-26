import random
import string
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..security import hash_password, verify_password, create_access_token
from ..services.email_service import send_password_reset_email

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(models.User).filter(models.User.email == user.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists.",
        )

    new_user = models.User(
        name=user.name,
        email=user.email,
        hashed_password=hash_password(user.password),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@router.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    # OAuth2PasswordRequestForm sends "username" — we treat that field as the email
    user = db.query(models.User).filter(models.User.email == form_data.username).first()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(data={"sub": str(user.id)})
    return {"access_token": access_token, "token_type": "bearer"}

RESET_CODE_EXPIRE_MINUTES = 15


def _generate_reset_code() -> str:
    return "".join(random.choices(string.digits, k=6))


@router.post("/forgot-password")
def forgot_password(payload: schemas.ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == payload.email).first()

    # Always return the same generic message whether or not the email exists --
    # this prevents an attacker from using this endpoint to discover which
    # emails are registered.
    generic_response = {"message": "If that email is registered, a reset code has been sent."}

    if not user:
        return generic_response

    code = _generate_reset_code()
    code_hash = hash_password(code)  # reuse the same bcrypt hashing used for passwords
    expires_at = datetime.utcnow() + timedelta(minutes=RESET_CODE_EXPIRE_MINUTES)

    reset_entry = models.PasswordResetCode(
        user_id=user.id,
        code_hash=code_hash,
        expires_at=expires_at,
    )
    db.add(reset_entry)
    db.commit()

    send_password_reset_email(user.email, code)  # failures are logged server-side, not leaked to client

    return generic_response


@router.post("/reset-password")
def reset_password(payload: schemas.ResetPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == payload.email).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset code.")

    reset_entry = (
        db.query(models.PasswordResetCode)
        .filter(
            models.PasswordResetCode.user_id == user.id,
            models.PasswordResetCode.is_used == False,  # noqa: E712
            models.PasswordResetCode.expires_at > datetime.utcnow(),
        )
        .order_by(models.PasswordResetCode.created_at.desc())
        .first()
    )

    if not reset_entry or not verify_password(payload.code, reset_entry.code_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset code.")

    user.hashed_password = hash_password(payload.new_password)
    reset_entry.is_used = True
    db.commit()

    return {"message": "Password reset successfully. You can now log in with your new password."}