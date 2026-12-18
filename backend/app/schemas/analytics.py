from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.schemas.recording import RecordingOut


class TypeCount(BaseModel):
    recording_type: str
    count: int


class DayCount(BaseModel):
    date: str
    count: int


class ActivityItem(BaseModel):
    id: UUID
    message: str
    created_at: datetime


class DashboardResponse(BaseModel):
    total_recordings: int
    total_audio_seconds: float
    total_summaries: int
    total_notes: int
    estimated_time_saved_seconds: float
    processing_count: int
    recordings_by_type: list[TypeCount]
    uploads_by_day: list[DayCount]
    recent_recordings: list[RecordingOut]
    recent_activity: list[ActivityItem]
