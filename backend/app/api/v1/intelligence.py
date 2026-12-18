import json
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AppError
from app.models.knowledge import (
    ActionItem,
    Chapter,
    Conversation,
    ConversationMessage,
    Flashcard,
    GeneratedQuestion,
    Speaker,
    StudyNote,
    Summary,
    TranscriptSegment,
)
from app.models.recording import Recording
from app.models.user import User
from app.schemas.intelligence import (
    ActionOut,
    ActionUpdate,
    AskRequest,
    AskResponse,
    CardOut,
    ChapterOut,
    CitationOut,
    JobOut,
    MessageOut,
    ModelOut,
    NoteOut,
    QuestionOut,
    SearchHitOut,
    SegmentOut,
    SpeakerOut,
    SpeakerUpdate,
    SummaryOut,
    SummaryUpdate,
)
from app.services.cursor_notes import write_notes
from app.services.exports import table_csv, transcript_pdf, transcript_text
from app.services.intelligence import DraftSegment, build_chapters, build_summaries
from app.services.model_registry import ensure_registered
from app.services.pipeline import latest_job, prepare_and_run
from app.services.rag import answer_from_recording, keyword_search, semantic_search
from app.services.recording_service import get_owned_recording
from app.utils.time import utcnow

router = APIRouter(tags=["intelligence"])


def _job_or_empty(db: Session, recording: Recording) -> JobOut:
    job = latest_job(db, recording.id)
    if job is None:
        return JobOut(
            id=recording.id,
            recording_id=recording.id,
            status="not_started",
            stage=None,
            progress=0,
            error_message=None,
        )
    return JobOut.model_validate(job)


def _segments(db: Session, recording_id: UUID) -> list[SegmentOut]:
    rows = db.execute(
        select(TranscriptSegment, Speaker)
        .outerjoin(Speaker, Speaker.id == TranscriptSegment.speaker_id)
        .where(TranscriptSegment.recording_id == recording_id)
        .order_by(TranscriptSegment.sequence)
    ).all()
    items: list[SegmentOut] = []
    for segment, speaker in rows:
        payload = SegmentOut.model_validate(segment)
        payload.speaker_name = speaker.display_name if speaker else None
        items.append(payload)
    return items


@router.post("/recordings/{recording_id}/process", response_model=JobOut)
def process_recording(
    recording_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobOut:
    recording = get_owned_recording(db, user, recording_id)
    try:
        job = prepare_and_run(db, recording) if get_settings().inline_processing else _enqueue_only(db, recording)
    except AppError:
        raise
    except Exception:
        job = latest_job(db, recording.id)
        message = job.error_message if job and job.error_message else "Processing failed."
        raise AppError(422, message) from None
    return JobOut.model_validate(job)


def _enqueue_only(db: Session, recording: Recording):
    from app.services.pipeline import enqueue

    job = enqueue(db, recording)
    recording.status = "processing"
    db.flush()
    return job


@router.get("/recordings/{recording_id}/job", response_model=JobOut)
def recording_job(
    recording_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobOut:
    recording = get_owned_recording(db, user, recording_id)
    return _job_or_empty(db, recording)


@router.get("/recordings/{recording_id}/transcript", response_model=list[SegmentOut])
def transcript(
    recording_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SegmentOut]:
    recording = get_owned_recording(db, user, recording_id)
    return _segments(db, recording.id)


@router.get("/recordings/{recording_id}/speakers", response_model=list[SpeakerOut])
def speakers(
    recording_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Speaker]:
    recording = get_owned_recording(db, user, recording_id)
    return list(db.scalars(select(Speaker).where(Speaker.recording_id == recording.id).order_by(Speaker.label)).all())


@router.patch("/speakers/{speaker_id}", response_model=SpeakerOut)
def rename_speaker(
    speaker_id: UUID,
    payload: SpeakerUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Speaker:
    speaker = db.get(Speaker, speaker_id)
    if speaker is None:
        raise AppError(404, "Speaker not found.")
    get_owned_recording(db, user, speaker.recording_id)
    speaker.display_name = payload.display_name.strip()
    db.flush()
    return speaker


@router.get("/recordings/{recording_id}/chapters", response_model=list[ChapterOut])
def chapters(
    recording_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Chapter]:
    recording = get_owned_recording(db, user, recording_id)
    return list(db.scalars(select(Chapter).where(Chapter.recording_id == recording.id).order_by(Chapter.sequence)).all())


@router.get("/recordings/{recording_id}/summaries", response_model=list[SummaryOut])
def summaries(
    recording_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Summary]:
    recording = get_owned_recording(db, user, recording_id)
    return list(db.scalars(select(Summary).where(Summary.recording_id == recording.id)).all())


@router.patch("/summaries/{summary_id}", response_model=SummaryOut)
def edit_summary(
    summary_id: UUID,
    payload: SummaryUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Summary:
    summary = db.get(Summary, summary_id)
    if summary is None:
        raise AppError(404, "Summary not found.")
    get_owned_recording(db, user, summary.recording_id)
    summary.content = payload.content.strip()
    summary.edited = True
    summary.updated_at = utcnow()
    db.flush()
    return summary


@router.post("/recordings/{recording_id}/summaries/regenerate", response_model=list[SummaryOut])
def regenerate_summaries(
    recording_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Summary]:
    recording = get_owned_recording(db, user, recording_id)
    rows = db.scalars(
        select(TranscriptSegment).where(TranscriptSegment.recording_id == recording.id).order_by(TranscriptSegment.sequence)
    ).all()
    if not rows:
        raise AppError(400, "Process the recording before regenerating the summary.")
    drafts = [
        DraftSegment(
            row.start_seconds,
            row.end_seconds,
            row.text,
            row.confidence,
            0,
            row.topic_label or "discussion",
            row.discourse_label or "informational",
        )
        for row in rows
    ]
    written = write_notes(recording.title, recording.recording_type, drafts)
    texts = written.summaries if written else build_summaries(drafts, build_chapters(drafts), recording.title)
    db.query(Summary).filter(Summary.recording_id == recording.id).delete(synchronize_session=False)
    created: list[Summary] = []
    for kind, content in texts.items():
        summary = Summary(recording_id=recording.id, kind=kind, content=content, edited=False)
        db.add(summary)
        created.append(summary)
    db.flush()
    return created


@router.get("/recordings/{recording_id}/notes", response_model=list[NoteOut])
def notes(
    recording_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[StudyNote]:
    recording = get_owned_recording(db, user, recording_id)
    return list(db.scalars(select(StudyNote).where(StudyNote.recording_id == recording.id)).all())


@router.get("/recordings/{recording_id}/questions", response_model=list[QuestionOut])
def questions(
    recording_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[QuestionOut]:
    recording = get_owned_recording(db, user, recording_id)
    rows = db.scalars(select(GeneratedQuestion).where(GeneratedQuestion.recording_id == recording.id)).all()
    return [
        QuestionOut(
            id=row.id,
            kind=row.kind,
            prompt=row.prompt,
            choices=json.loads(row.choices_json) if row.choices_json else None,
            answer=row.answer,
            source_text=row.source_text,
            start_seconds=row.start_seconds,
        )
        for row in rows
    ]


@router.get("/recordings/{recording_id}/flashcards", response_model=list[CardOut])
def flashcards(
    recording_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Flashcard]:
    recording = get_owned_recording(db, user, recording_id)
    return list(db.scalars(select(Flashcard).where(Flashcard.recording_id == recording.id)).all())


@router.get("/recordings/{recording_id}/action-items", response_model=list[ActionOut])
def action_items(
    recording_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ActionItem]:
    recording = get_owned_recording(db, user, recording_id)
    return list(db.scalars(select(ActionItem).where(ActionItem.recording_id == recording.id)).all())


@router.patch("/action-items/{item_id}", response_model=ActionOut)
def update_action_item(
    item_id: UUID,
    payload: ActionUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActionItem:
    item = db.get(ActionItem, item_id)
    if item is None:
        raise AppError(404, "Action item not found.")
    get_owned_recording(db, user, item.recording_id)
    if payload.task is not None:
        item.task = payload.task.strip()
    if payload.assignee is not None:
        item.assignee = payload.assignee.strip() or None
    if payload.deadline_text is not None:
        item.deadline_text = payload.deadline_text.strip() or None
    if payload.status is not None:
        item.status = payload.status
    db.flush()
    return item


@router.get("/search", response_model=list[SearchHitOut])
def search(
    q: str = Query(min_length=2, max_length=200),
    mode: str = Query(default="keyword", pattern="^(keyword|semantic)$"),
    recording_type: str | None = None,
    recording_id: UUID | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SearchHitOut]:
    if recording_id is not None:
        get_owned_recording(db, user, recording_id)
    hits = (
        keyword_search(db, user, q, recording_id=recording_id, recording_type=recording_type)
        if mode == "keyword"
        else semantic_search(db, user, q, recording_id=recording_id, recording_type=recording_type)
    )
    return [SearchHitOut.model_validate(hit) for hit in hits]


@router.post("/ask", response_model=AskResponse)
def ask(
    payload: AskRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AskResponse:
    if payload.recording_id is None:
        raise AppError(400, "Choose a recording to ask about.")
    recording = get_owned_recording(db, user, payload.recording_id)
    if recording.status != "ready":
        raise AppError(400, "Process the recording before asking a question.")
    conversation, content, citations = answer_from_recording(
        db, user, recording, payload.question.strip(), payload.conversation_id
    )
    return AskResponse(
        conversation_id=conversation.id,
        answer=content,
        citations=[CitationOut.model_validate(item) for item in citations],
    )


@router.get("/recordings/{recording_id}/messages", response_model=list[MessageOut])
def messages(
    recording_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MessageOut]:
    recording = get_owned_recording(db, user, recording_id)
    rows = db.execute(
        select(ConversationMessage, Conversation)
        .join(Conversation, Conversation.id == ConversationMessage.conversation_id)
        .where(Conversation.user_id == user.id, Conversation.recording_id == recording.id)
        .order_by(ConversationMessage.created_at)
    ).all()
    items: list[MessageOut] = []
    for message, _conversation in rows:
        raw = json.loads(message.citations_json) if message.citations_json else []
        items.append(
            MessageOut(
                id=message.id,
                role=message.role,
                content=message.content,
                citations=[CitationOut.model_validate(item) for item in raw],
                created_at=message.created_at,
            )
        )
    return items


@router.get("/recordings/{recording_id}/export")
def export_recording(
    recording_id: UUID,
    file_format: str = Query(alias="format", pattern="^(txt|pdf|csv)$"),
    kind: str = Query(default="transcript", pattern="^(transcript|actions|flashcards)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    recording = get_owned_recording(db, user, recording_id)
    stem = "".join(ch if ch.isalnum() else "-" for ch in recording.title).strip("-") or "recording"
    if file_format == "pdf":
        payload = transcript_pdf(db, recording)
        media = "application/pdf"
        name = f"{stem}.pdf"
    elif file_format == "csv":
        payload = table_csv(db, recording, kind).encode("utf-8")
        media = "text/csv"
        name = f"{stem}-{kind}.csv"
    else:
        payload = transcript_text(db, recording).encode("utf-8")
        media = "text/plain"
        name = f"{stem}.txt"
    return Response(content=payload, media_type=media, headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.get("/models", response_model=list[ModelOut])
def models(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[ModelOut]:
    del user
    rows = ensure_registered(db)
    items: list[ModelOut] = []
    for row in rows:
        metrics = json.loads(row.metrics_json)
        items.append(
            ModelOut(
                name=row.name,
                version=row.version,
                accuracy=metrics.get("accuracy"),
                precision=metrics.get("precision"),
                recall=metrics.get("recall"),
                f1=metrics.get("f1"),
                train_size=metrics.get("train_size"),
                holdout_size=metrics.get("holdout_size"),
            )
        )
    return items
