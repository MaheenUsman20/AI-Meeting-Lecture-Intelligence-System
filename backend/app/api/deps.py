from uuid import UUID

import jwt
from fastapi import Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.security import decode_token
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


def _user_from_access_token(db: Session, token: str) -> User:
    try:
        payload = decode_token(token)
    except jwt.PyJWTError as exc:
        raise AppError(401, "Not authenticated.") from exc
    if payload.get("type") != "access":
        raise AppError(401, "Not authenticated.")
    try:
        user_id = UUID(str(payload.get("sub")))
    except (TypeError, ValueError) as exc:
        raise AppError(401, "Not authenticated.") from exc
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AppError(401, "Not authenticated.")
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError(401, "Not authenticated.")
    return _user_from_access_token(db, credentials.credentials)


def get_media_user(
    recording_id: UUID,
    access_token: str | None = Query(default=None),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    token = access_token or (credentials.credentials if credentials else None)
    if not token:
        raise AppError(401, "Not authenticated.")
    try:
        payload = decode_token(token)
    except jwt.PyJWTError as exc:
        raise AppError(401, "Not authenticated.") from exc
    token_type = payload.get("type")
    if token_type == "media":
        if payload.get("recording_id") != str(recording_id):
            raise AppError(401, "Not authenticated.")
    elif token_type != "access":
        raise AppError(401, "Not authenticated.")
    try:
        user_id = UUID(str(payload.get("sub")))
    except (TypeError, ValueError) as exc:
        raise AppError(401, "Not authenticated.") from exc
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AppError(401, "Not authenticated.")
    return user
