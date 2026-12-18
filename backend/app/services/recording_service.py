import uuid
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.models.recording import Recording
from app.models.user import User
from app.schemas.recording import RecordingType, RecordingUpdate, RecordingUrlCreate
from app.services.audio_probe import probe_duration_seconds
from app.services.media_files import ALLOWED_EXTENSIONS, EXTENSION_MIME, extension_of
from app.services.storage_service import (
    delete_storage_key,
    download_direct_media,
    save_upload_file,
    validate_saved_media,
)
from app.utils.time import utcnow

PIPELINE_NOTE = "uploaded"


def _clean_title(title: str) -> str:
    cleaned = title.strip()
    if not cleaned or len(cleaned) > 200:
        raise AppError(422, "Title must be between 1 and 200 characters.")
    return cleaned


def _clean_description(description: str | None) -> str | None:
    if description is None:
        return None
    cleaned = description.strip()
    if len(cleaned) > 2000:
        raise AppError(422, "Description must be 2000 characters or fewer.")
    return cleaned or None


def _require_consent(consent: bool) -> None:
    if not consent:
        raise AppError(
            400,
            "Consent is required. Confirm you have the right to store this recording, including other people's voices.",
        )


def _create_recording(
    db: Session,
    user: User,
    *,
    title: str,
    description: str | None,
    recording_type: str,
    source_type: str,
    source_url: str | None,
    original_filename: str,
    storage_key: str,
    mime_type: str,
    file_size_bytes: int,
    duration_seconds: float | None,
) -> Recording:
    recording = Recording(
        owner_id=user.id,
        title=title,
        description=description,
        recording_type=recording_type,
        source_type=source_type,
        source_url=source_url,
        original_filename=original_filename[:255],
        storage_key=storage_key,
        mime_type=mime_type,
        file_size_bytes=file_size_bytes,
        duration_seconds=duration_seconds,
        consent_given=True,
        status=PIPELINE_NOTE,
    )
    db.add(recording)
    db.flush()
    return recording


def create_from_upload(
    db: Session,
    user: User,
    upload: UploadFile,
    title: str,
    description: str | None,
    recording_type: RecordingType,
    consent: bool,
) -> Recording:
    _require_consent(consent)
    cleaned_title = _clean_title(title)
    cleaned_description = _clean_description(description)
    original_name = Path(upload.filename or "recording").name
    extension = extension_of(original_name)
    if extension not in ALLOWED_EXTENSIONS:
        raise AppError(400, "Upload an mp3, wav, m4a, mp4, mov, or webm file.")
    settings = get_settings()
    recording_id = uuid.uuid4()
    storage_key = f"{user.id}/{recording_id}/original{extension}"
    destination = settings.upload_path / storage_key
    try:
        size = save_upload_file(upload, destination, settings.max_upload_bytes)
        validate_saved_media(destination, extension)
    except Exception:
        if destination.exists():
            destination.unlink(missing_ok=True)
        raise
    duration = probe_duration_seconds(destination)
    mime_type = EXTENSION_MIME.get(extension, upload.content_type or "application/octet-stream")
    return _create_recording(
        db,
        user,
        title=cleaned_title,
        description=cleaned_description,
        recording_type=recording_type.value,
        source_type="upload",
        source_url=None,
        original_filename=original_name,
        storage_key=storage_key.replace("\\", "/"),
        mime_type=mime_type,
        file_size_bytes=size,
        duration_seconds=duration,
    )


def create_from_url(db: Session, user: User, payload: RecordingUrlCreate) -> Recording:
    _require_consent(payload.consent)
    settings = get_settings()
    recording_id = uuid.uuid4()
    temp_key = f"{user.id}/{recording_id}/download.bin"
    destination = settings.upload_path / temp_key
    try:
        size, extension, filename = download_direct_media(str(payload.url), destination, settings.max_upload_bytes)
        final_key = f"{user.id}/{recording_id}/original{extension}"
        final_path = settings.upload_path / final_key
        destination.replace(final_path)
        validate_saved_media(final_path, extension)
    except Exception:
        delete_storage_key(f"{user.id}/{recording_id}/download.bin")
        parent = settings.upload_path / str(user.id) / str(recording_id)
        if parent.exists():
            delete_storage_key(f"{user.id}/{recording_id}/original.mp3")
        raise
    duration = probe_duration_seconds(final_path)
    return _create_recording(
        db,
        user,
        title=_clean_title(payload.title),
        description=_clean_description(payload.description),
        recording_type=payload.recording_type.value,
        source_type="url",
        source_url=str(payload.url),
        original_filename=filename,
        storage_key=final_key.replace("\\", "/"),
        mime_type=EXTENSION_MIME[extension],
        file_size_bytes=size,
        duration_seconds=duration,
    )


def get_owned_recording(db: Session, user: User, recording_id: uuid.UUID) -> Recording:
    recording = db.get(Recording, recording_id)
    if recording is None or recording.owner_id != user.id:
        raise AppError(404, "Recording not found.")
    return recording


def list_recordings(
    db: Session,
    user: User,
    *,
    page: int,
    page_size: int,
    query: str | None,
    recording_type: RecordingType | None,
) -> tuple[list[Recording], int]:
    filters = [Recording.owner_id == user.id]
    if recording_type is not None:
        filters.append(Recording.recording_type == recording_type.value)
    if query and query.strip():
        escaped = query.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        filters.append(or_(Recording.title.ilike(pattern, escape="\\"), Recording.description.ilike(pattern, escape="\\")))
    total = db.scalar(select(func.count()).select_from(Recording).where(*filters)) or 0
    rows = db.scalars(
        select(Recording)
        .where(*filters)
        .order_by(Recording.created_at.desc(), Recording.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(rows), int(total)


def update_recording(db: Session, user: User, recording_id: uuid.UUID, payload: RecordingUpdate) -> Recording:
    recording = get_owned_recording(db, user, recording_id)
    if payload.title is not None:
        recording.title = _clean_title(payload.title)
    if payload.description is not None:
        recording.description = _clean_description(payload.description)
    if payload.recording_type is not None:
        recording.recording_type = payload.recording_type.value
    recording.updated_at = utcnow()
    db.flush()
    return recording


def delete_recording(db: Session, user: User, recording_id: uuid.UUID) -> None:
    recording = get_owned_recording(db, user, recording_id)
    storage_key = recording.storage_key
    db.delete(recording)
    db.flush()
    delete_storage_key(storage_key)
