import logging
import secrets
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.security import create_token, hash_password, hash_token, verify_password
from app.models.user import PasswordResetToken, RefreshToken, User
from app.schemas.auth import TokenPair
from app.schemas.user import UserOut
from app.utils.time import ensure_utc, utcnow

logger = logging.getLogger(__name__)


def validate_password_strength(password: str) -> None:
    if len(password) < 8 or len(password) > 128:
        raise AppError(422, "Password must be between 8 and 128 characters.")
    if not any(character.isalpha() for character in password) or not any(character.isdigit() for character in password):
        raise AppError(422, "Password must include a letter and a number.")


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == normalize_email(email)))


def issue_tokens(db: Session, user: User) -> TokenPair:
    settings = get_settings()
    access = create_token(user.id, "access", timedelta(minutes=settings.access_token_expire_minutes))
    refresh = create_token(user.id, "refresh", timedelta(days=settings.refresh_token_expire_days))
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(refresh),
            expires_at=utcnow() + timedelta(days=settings.refresh_token_expire_days),
        )
    )
    db.flush()
    return TokenPair(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
    )


def register_user(db: Session, email: str, full_name: str, password: str) -> TokenPair:
    validate_password_strength(password)
    normalized = normalize_email(email)
    if get_user_by_email(db, normalized):
        raise AppError(409, "An account with this email already exists.")
    name = full_name.strip()
    if not name:
        raise AppError(422, "Enter your name.")
    user = User(email=normalized, full_name=name, password_hash=hash_password(password))
    db.add(user)
    db.flush()
    return issue_tokens(db, user)


def authenticate(db: Session, email: str, password: str) -> TokenPair:
    user = get_user_by_email(db, email)
    if user is None or not user.is_active or not verify_password(password, user.password_hash):
        raise AppError(401, "Incorrect email or password.")
    return issue_tokens(db, user)


def rotate_refresh_token(db: Session, raw_token: str) -> TokenPair:
    token_row = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_token)))
    if token_row is None or ensure_utc(token_row.expires_at) < utcnow():
        raise AppError(401, "Session expired. Sign in again.")
    user = db.get(User, token_row.user_id)
    if user is None or not user.is_active:
        raise AppError(401, "Session expired. Sign in again.")
    db.delete(token_row)
    db.flush()
    return issue_tokens(db, user)


def revoke_refresh_token(db: Session, raw_token: str | None) -> None:
    if not raw_token:
        return
    token_row = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_token)))
    if token_row is not None:
        db.delete(token_row)


def revoke_all_refresh_tokens(db: Session, user_id) -> None:
    rows = db.scalars(select(RefreshToken).where(RefreshToken.user_id == user_id)).all()
    for row in rows:
        db.delete(row)


def request_password_reset(db: Session, email: str) -> None:
    user = get_user_by_email(db, email)
    if user is None:
        return
    now = utcnow()
    existing = db.scalars(
        select(PasswordResetToken).where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
    ).all()
    for row in existing:
        row.used_at = now
    raw = secrets.token_urlsafe(32)
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hash_token(raw),
            expires_at=now + timedelta(minutes=30),
        )
    )
    db.flush()
    settings = get_settings()
    link = f"{settings.frontend_url.rstrip('/')}/reset-password?token={raw}"
    logger.info("Password reset link for %s: %s", user.email, link)


def reset_password(db: Session, raw_token: str, new_password: str) -> None:
    validate_password_strength(new_password)
    token_row = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_token(raw_token)))
    now = utcnow()
    if token_row is None or token_row.used_at is not None or ensure_utc(token_row.expires_at) < now:
        raise AppError(400, "This reset link is invalid or has expired.")
    user = db.get(User, token_row.user_id)
    if user is None:
        raise AppError(400, "This reset link is invalid or has expired.")
    user.password_hash = hash_password(new_password)
    user.updated_at = now
    token_row.used_at = now
    revoke_all_refresh_tokens(db, user.id)


def update_profile(db: Session, user: User, full_name: str) -> User:
    name = full_name.strip()
    if not name:
        raise AppError(422, "Enter your name.")
    user.full_name = name
    user.updated_at = utcnow()
    db.flush()
    return user


def change_password(db: Session, user: User, current_password: str, new_password: str) -> None:
    if not verify_password(current_password, user.password_hash):
        raise AppError(400, "Current password is incorrect.")
    validate_password_strength(new_password)
    user.password_hash = hash_password(new_password)
    user.updated_at = utcnow()
    revoke_all_refresh_tokens(db, user.id)
