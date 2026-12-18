from datetime import timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_media_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.security import create_token
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.recording import (
    MediaTokenOut,
    RecordingOut,
    RecordingPage,
    RecordingType,
    RecordingUpdate,
    RecordingUrlCreate,
)
from app.services.recording_service import (
    create_from_upload,
    create_from_url,
    delete_recording,
    get_owned_recording,
    list_recordings,
    update_recording,
)
from app.services.storage_service import absolute_storage_path

router = APIRouter(prefix="/recordings", tags=["recordings"])


def _form_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


@router.post("/upload", response_model=RecordingOut, status_code=201)
def upload_recording(
    file: UploadFile = File(...),
    title: str = Form(...),
    description: str | None = Form(default=None),
    recording_type: RecordingType = Form(...),
    consent: str = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> RecordingOut:
    recording = create_from_upload(db, user, file, title, description, recording_type, _form_bool(consent))
    return RecordingOut.model_validate(recording)


@router.post("/from-url", response_model=RecordingOut, status_code=201)
def import_recording_url(
    payload: RecordingUrlCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> RecordingOut:
    recording = create_from_url(db, user, payload)
    return RecordingOut.model_validate(recording)


@router.get("", response_model=RecordingPage)
def get_recordings(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    q: str | None = Query(default=None, max_length=200),
    recording_type: RecordingType | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> RecordingPage:
    items, total = list_recordings(
        db, user, page=page, page_size=page_size, query=q, recording_type=recording_type
    )
    return RecordingPage(
        items=[RecordingOut.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{recording_id}", response_model=RecordingOut)
def get_recording(
    recording_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> RecordingOut:
    return RecordingOut.model_validate(get_owned_recording(db, user, recording_id))


@router.patch("/{recording_id}", response_model=RecordingOut)
def patch_recording(
    recording_id: UUID,
    payload: RecordingUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> RecordingOut:
    return RecordingOut.model_validate(update_recording(db, user, recording_id, payload))


@router.delete("/{recording_id}", response_model=MessageResponse)
def remove_recording(
    recording_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> MessageResponse:
    delete_recording(db, user, recording_id)
    return MessageResponse(detail="Recording deleted.")


@router.post("/{recording_id}/media-token", response_model=MediaTokenOut)
def create_media_token(
    recording_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> MediaTokenOut:
    get_owned_recording(db, user, recording_id)
    settings = get_settings()
    token = create_token(
        user.id,
        "media",
        timedelta(minutes=settings.media_token_expire_minutes),
        extra={"recording_id": str(recording_id)},
    )
    return MediaTokenOut(token=token, expires_in=settings.media_token_expire_minutes * 60)


@router.get("/{recording_id}/media")
def stream_recording(
    recording_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_media_user),
) -> FileResponse:
    recording = get_owned_recording(db, user, recording_id)
    path = absolute_storage_path(recording.storage_key)
    if not path.is_file():
        raise AppError(404, "Recording file is missing.")
    return FileResponse(
        path,
        media_type=recording.mime_type,
        filename=recording.original_filename,
        content_disposition_type="inline",
    )
