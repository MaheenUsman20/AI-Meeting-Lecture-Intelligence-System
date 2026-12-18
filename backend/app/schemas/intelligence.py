from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    recording_id: UUID
    status: str
    stage: str | None
    progress: int
    error_message: str | None


class SegmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sequence: int
    start_seconds: float
    end_seconds: float
    text: str
    confidence: float | None
    language: str | None
    topic_label: str | None
    discourse_label: str | None
    speaker_name: str | None = None


class SpeakerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    label: str
    display_name: str


class SpeakerUpdate(BaseModel):
    display_name: str = Field(min_length=1, max_length=80)


class ChapterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sequence: int
    title: str
    topic_label: str
    start_seconds: float
    end_seconds: float
    summary_text: str


class SummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    kind: str
    content: str
    edited: bool
    updated_at: datetime


class SummaryUpdate(BaseModel):
    content: str = Field(min_length=1, max_length=20000)


class ActionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    task: str
    assignee: str | None
    deadline_text: str | None
    status: str
    confidence: float
    source_text: str


class ActionUpdate(BaseModel):
    task: str | None = Field(default=None, min_length=1, max_length=2000)
    assignee: str | None = Field(default=None, max_length=120)
    deadline_text: str | None = Field(default=None, max_length=120)
    status: str | None = Field(default=None, pattern="^(open|done)$")


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    heading: str
    content: str
    kind: str
    start_seconds: float | None


class QuestionOut(BaseModel):
    id: UUID
    kind: str
    prompt: str
    choices: list[str] | None
    answer: str | None
    source_text: str
    start_seconds: float | None


class CardOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    front: str
    back: str
    source_text: str


class SearchHitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    recording_id: UUID
    recording_title: str
    recording_type: str
    segment_id: UUID
    start_seconds: float
    end_seconds: float
    text: str
    speaker: str | None
    score: float | None


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    recording_id: UUID | None = None
    conversation_id: UUID | None = None


class CitationOut(BaseModel):
    segment_id: UUID
    recording_id: UUID
    start_seconds: float
    text: str
    score: float | None = None


class AskResponse(BaseModel):
    conversation_id: UUID
    answer: str
    citations: list[CitationOut]


class MessageOut(BaseModel):
    id: UUID
    role: str
    content: str
    citations: list[CitationOut]
    created_at: datetime


class ModelOut(BaseModel):
    name: str
    version: str
    accuracy: float | None
    precision: float | None
    recall: float | None
    f1: float | None
    train_size: int | None
    holdout_size: int | None
