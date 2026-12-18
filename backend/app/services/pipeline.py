from __future__ import annotations

import logging
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.knowledge import (
    ActionItem,
    Chapter,
    Embedding,
    Flashcard,
    GeneratedQuestion,
    Speaker,
    StudyNote,
    Summary,
    TranscriptSegment,
)
from app.models.recording import ProcessingJob, Recording
from app.services.cursor_notes import write_notes
from app.services.embeddings import embed_corpus, vector_to_json
from app.services.intelligence import (
    build_actions,
    build_chapters,
    build_study_material,
    build_summaries,
    dumps_choices,
    label_segments,
)
from app.services.speech import assign_speakers, extract_wav, transcribe, vocabulary_hint
from app.services.storage_service import absolute_storage_path
from app.utils.time import utcnow

logger = logging.getLogger("mindscribe.pipeline")

ACTIVE_STAGES = {
    "extracting audio",
    "transcribing",
    "identifying speakers",
    "segmenting topics",
    "generating summary",
    "extracting information",
    "indexing",
}


def latest_job(db: Session, recording_id: UUID) -> ProcessingJob | None:
    return db.scalar(
        select(ProcessingJob)
        .where(ProcessingJob.recording_id == recording_id)
        .order_by(ProcessingJob.created_at.desc())
    )


def enqueue(db: Session, recording: Recording) -> ProcessingJob:
    from app.core.exceptions import AppError

    job = latest_job(db, recording.id)
    if job is not None and job.status in ACTIVE_STAGES:
        raise AppError(409, "This recording is already being processed.")
    if job is None:
        job = ProcessingJob(recording_id=recording.id, status="pending", stage="pending", progress=0)
        db.add(job)
    else:
        job.status = "pending"
        job.stage = "pending"
        job.progress = 0
        job.error_message = None
        job.updated_at = utcnow()
    recording.updated_at = utcnow()
    db.flush()
    return job


def claim_next(db: Session) -> UUID | None:
    statement = (
        select(ProcessingJob).where(ProcessingJob.status == "pending").order_by(ProcessingJob.created_at).limit(1)
    )
    bind = db.get_bind()
    if bind is not None and bind.dialect.name == "postgresql":
        statement = statement.with_for_update(skip_locked=True)
    job = db.scalar(statement)
    if job is None:
        return None
    recording = db.get(Recording, job.recording_id)
    if recording is None:
        job.status = "failed"
        job.error_message = "Recording no longer exists."
        db.commit()
        return None
    job.status = "extracting audio"
    job.stage = "extracting audio"
    job.progress = 5
    recording.status = "processing"
    recording.updated_at = utcnow()
    db.commit()
    return recording.id


INTERRUPTED_MESSAGE = "Processing stopped because the server restarted. Press Process to try again."


def fail_interrupted(db: Session) -> int:
    """Mark jobs left mid-run by a server restart as failed, so they can be started again.

    Only one worker runs, so at startup nothing can really be in progress. Without
    this a recording would stay on "processing" forever after a crash.
    """
    jobs = db.scalars(select(ProcessingJob).where(ProcessingJob.status.in_(ACTIVE_STAGES))).all()
    for job in jobs:
        job.status = "failed"
        job.stage = "failed"
        job.error_message = INTERRUPTED_MESSAGE
        job.updated_at = utcnow()
        recording = db.get(Recording, job.recording_id)
        if recording is not None:
            recording.status = "failed"
            recording.updated_at = utcnow()
    db.commit()
    return len(jobs)


def _stage(db: Session, job: ProcessingJob, recording: Recording, stage: str, progress: int) -> None:
    job.status = stage
    job.stage = stage
    job.progress = progress
    job.updated_at = utcnow()
    recording.updated_at = utcnow()
    db.commit()


def _clear(db: Session, recording_id: UUID) -> None:
    for model in (
        Embedding,
        Flashcard,
        GeneratedQuestion,
        StudyNote,
        ActionItem,
        Summary,
        Chapter,
        TranscriptSegment,
        Speaker,
    ):
        db.execute(delete(model).where(model.recording_id == recording_id))
    db.flush()


def _fail(db: Session, recording_id: UUID, message: str) -> None:
    db.rollback()
    recording = db.get(Recording, recording_id)
    job = latest_job(db, recording_id)
    if recording is not None:
        recording.status = "failed"
        recording.updated_at = utcnow()
    if job is not None:
        job.status = "failed"
        job.stage = "failed"
        job.error_message = message[:500]
        job.updated_at = utcnow()
    db.commit()


def run_pipeline(db: Session, recording_id: UUID) -> None:
    recording = db.get(Recording, recording_id)
    job = latest_job(db, recording_id)
    if recording is None or job is None:
        return
    try:
        recording.status = "processing"
        _clear(db, recording.id)
        _stage(db, job, recording, "extracting audio", 10)
        source = absolute_storage_path(recording.storage_key)
        wav_path = source.parent / "audio.wav"
        extract_wav(source, wav_path)

        _stage(db, job, recording, "transcribing", 30)
        language, chunks = transcribe(wav_path, vocabulary_hint(recording.title, recording.original_filename))
        if not chunks:
            raise RuntimeError("No speech was detected in this recording.")
        recording.language = language

        _stage(db, job, recording, "identifying speakers", 50)
        speaker_indexes = assign_speakers(wav_path, chunks)
        _stage(db, job, recording, "segmenting topics", 62)
        segments = label_segments(chunks, speaker_indexes)

        _stage(db, job, recording, "generating summary", 74)
        # Cursor writes the chapters and notes from the transcript. If it cannot
        # be reached, they are built on this computer instead.
        written = write_notes(recording.title, recording.recording_type, segments)
        chapters = written.chapters if written else build_chapters(segments)
        summaries = written.summaries if written else build_summaries(segments, chapters, recording.title)
        _stage(db, job, recording, "extracting information", 84)
        ordered_speakers = sorted(set(speaker_indexes))
        speaker_rows: dict[int, Speaker] = {}
        for position, cluster in enumerate(ordered_speakers, start=1):
            name = f"Speaker {position}"
            row = Speaker(recording_id=recording.id, cluster_index=cluster, label=name, display_name=name)
            db.add(row)
            speaker_rows[cluster] = row
        db.flush()
        speaker_names = {cluster: row.display_name for cluster, row in speaker_rows.items()}

        segment_rows: list[TranscriptSegment] = []
        for sequence, draft in enumerate(segments):
            row = TranscriptSegment(
                recording_id=recording.id,
                speaker_id=speaker_rows[draft.speaker_index].id,
                sequence=sequence,
                start_seconds=draft.start,
                end_seconds=draft.end,
                text=draft.text,
                confidence=draft.confidence,
                language=language,
                topic_label=draft.topic,
                discourse_label=draft.discourse,
            )
            db.add(row)
            segment_rows.append(row)
        db.flush()
        for sequence, chapter in enumerate(chapters):
            db.add(
                Chapter(
                    recording_id=recording.id,
                    sequence=sequence,
                    title=chapter.title[:200],
                    topic_label=chapter.topic,
                    start_seconds=chapter.start,
                    end_seconds=chapter.end,
                    summary_text=chapter.summary,
                )
            )
        for kind, content in summaries.items():
            db.add(Summary(recording_id=recording.id, kind=kind, content=content, edited=False))
        for item in written.actions if written else build_actions(segments, speaker_names):
            db.add(
                ActionItem(
                    recording_id=recording.id,
                    task=item["task"],
                    assignee=item["assignee"],
                    deadline_text=item["deadline_text"],
                    status="open",
                    confidence=item["confidence"],
                    source_text=item["source_text"],
                )
            )
        if written:
            notes, questions, cards = written.notes, written.questions, written.cards
        else:
            notes, questions, cards = build_study_material(recording.recording_type, segments)
        for note in notes:
            db.add(
                StudyNote(
                    recording_id=recording.id,
                    heading=note["heading"],
                    content=note["content"],
                    kind=note["kind"],
                    start_seconds=note["start"],
                )
            )
        for question in questions:
            db.add(
                GeneratedQuestion(
                    recording_id=recording.id,
                    kind=question["kind"],
                    prompt=question["prompt"],
                    choices_json=dumps_choices(question["choices"]),
                    answer=question["answer"],
                    source_text=question["source_text"],
                    start_seconds=question["start"],
                )
            )
        for card in cards:
            db.add(
                Flashcard(
                    recording_id=recording.id,
                    front=card["front"],
                    back=card["back"],
                    source_text=card["source_text"],
                )
            )

        _stage(db, job, recording, "indexing", 92)
        texts = [row.text for row in segment_rows]
        model_name, vectors, _path = embed_corpus(texts, source.parent / "tfidf.pkl")
        for row, vector in zip(segment_rows, vectors, strict=True):
            db.add(
                Embedding(
                    recording_id=recording.id,
                    segment_id=row.id,
                    model_name=model_name,
                    vector_json=vector_to_json(vector),
                )
            )
        job.status = "completed"
        job.stage = "completed"
        job.progress = 100
        job.error_message = None
        job.updated_at = utcnow()
        recording.status = "ready"
        recording.updated_at = utcnow()
        db.commit()
    except Exception as exc:
        logger.exception("Processing failed for %s", recording_id)
        _fail(db, recording_id, str(exc) or "Processing failed.")
        raise


def prepare_and_run(db: Session, recording: Recording) -> ProcessingJob:
    enqueue(db, recording)
    db.commit()
    run_pipeline(db, recording.id)
    job = latest_job(db, recording.id)
    if job is None:
        raise RuntimeError("Processing did not start.")
    return job
