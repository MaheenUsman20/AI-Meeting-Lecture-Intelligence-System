from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class RecordingType(str, Enum):
    lecture = "lecture"
    meeting = "meeting"
    interview = "interview"
    seminar = "seminar"
    other = "other"


class RecordingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str | None
    recording_type: RecordingType
    source_type: str
    original_filename: str
    mime_type: str
    file_size_bytes: int
    duration_seconds: float | None
    consent_given: bool
    status: str
    language: str | None = None
    created_at: datetime
    updated_at: datetime


class RecordingPage(BaseModel):
    items: list[RecordingOut]
    total: int
    page: int
    page_size: int


class RecordingUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    recording_type: RecordingType | None = None


class RecordingUrlCreate(BaseModel):
    url: HttpUrl
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    recording_type: RecordingType
    consent: bool


class MediaTokenOut(BaseModel):
    token: str
    expires_in: int
