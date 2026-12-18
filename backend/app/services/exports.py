from __future__ import annotations

import csv
import io

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge import ActionItem, Chapter, Flashcard, Summary, TranscriptSegment
from app.models.recording import Recording


def _clock(seconds: float) -> str:
    total = max(0, int(seconds))
    return f"{total // 60:02d}:{total % 60:02d}"


def transcript_text(db: Session, recording: Recording) -> str:
    segments = db.scalars(
        select(TranscriptSegment).where(TranscriptSegment.recording_id == recording.id).order_by(TranscriptSegment.sequence)
    ).all()
    summaries = db.scalars(select(Summary).where(Summary.recording_id == recording.id)).all()
    chapters = db.scalars(
        select(Chapter).where(Chapter.recording_id == recording.id).order_by(Chapter.sequence)
    ).all()
    lines = [recording.title, ""]
    for summary in summaries:
        lines.extend([summary.kind.capitalize(), summary.content, ""])
    if chapters:
        lines.append("Chapters")
        for chapter in chapters:
            lines.append(f"{_clock(chapter.start_seconds)} {chapter.title}")
        lines.append("")
    lines.append("Transcript")
    for segment in segments:
        lines.append(f"[{_clock(segment.start_seconds)}] {segment.text}")
    return "\n".join(lines).strip() + "\n"


def transcript_pdf(db: Session, recording: Recording) -> bytes:
    buffer = io.BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=letter, title=recording.title)
    styles = getSampleStyleSheet()
    story = [Paragraph(recording.title, styles["Title"]), Spacer(1, 12)]
    for block in transcript_text(db, recording).split("\n"):
        safe = block.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") or " "
        story.append(Paragraph(safe, styles["BodyText"]))
        story.append(Spacer(1, 4))
    document.build(story)
    return buffer.getvalue()


def table_csv(db: Session, recording: Recording, kind: str) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    if kind == "actions":
        writer.writerow(["task", "assignee", "deadline", "status", "source"])
        rows = db.scalars(select(ActionItem).where(ActionItem.recording_id == recording.id)).all()
        for row in rows:
            writer.writerow([row.task, row.assignee or "", row.deadline_text or "", row.status, row.source_text])
    elif kind == "flashcards":
        writer.writerow(["front", "back", "source"])
        rows = db.scalars(select(Flashcard).where(Flashcard.recording_id == recording.id)).all()
        for row in rows:
            writer.writerow([row.front, row.back, row.source_text])
    else:
        writer.writerow(["start_seconds", "end_seconds", "text"])
        rows = db.scalars(
            select(TranscriptSegment)
            .where(TranscriptSegment.recording_id == recording.id)
            .order_by(TranscriptSegment.sequence)
        ).all()
        for row in rows:
            writer.writerow([f"{row.start_seconds:.2f}", f"{row.end_seconds:.2f}", row.text])
    return buffer.getvalue()
