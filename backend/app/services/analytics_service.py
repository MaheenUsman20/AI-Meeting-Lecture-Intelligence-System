from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.knowledge import StudyNote, Summary
from app.models.recording import Recording
from app.models.user import User
from app.schemas.analytics import ActivityItem, DashboardResponse, DayCount, TypeCount
from app.schemas.recording import RecordingOut
from app.utils.time import utcnow


def build_dashboard(db: Session, user: User) -> DashboardResponse:
    owner = Recording.owner_id == user.id
    total = int(db.scalar(select(func.count()).select_from(Recording).where(owner)) or 0)
    seconds = float(db.scalar(select(func.coalesce(func.sum(Recording.duration_seconds), 0.0)).where(owner)) or 0.0)
    type_rows = db.execute(
        select(Recording.recording_type, func.count()).where(owner).group_by(Recording.recording_type)
    ).all()
    recent = db.scalars(select(Recording).where(owner).order_by(Recording.created_at.desc()).limit(6)).all()
    summary_count = int(
        db.scalar(
            select(func.count())
            .select_from(Summary)
            .join(Recording, Recording.id == Summary.recording_id)
            .where(owner, Summary.kind == "short")
        )
        or 0
    )
    note_count = int(
        db.scalar(
            select(func.count()).select_from(StudyNote).join(Recording, Recording.id == StudyNote.recording_id).where(owner)
        )
        or 0
    )
    saved = float(
        db.scalar(
            select(func.coalesce(func.sum(Recording.duration_seconds), 0.0)).where(owner, Recording.status == "ready")
        )
        or 0.0
    )
    processing = int(
        db.scalar(select(func.count()).select_from(Recording).where(owner, Recording.status == "processing")) or 0
    )
    finished = db.scalars(
        select(Recording).where(owner, Recording.status == "ready").order_by(Recording.updated_at.desc()).limit(4)
    ).all()

    today = utcnow().date()
    window = [(today - timedelta(days=offset)).isoformat() for offset in range(13, -1, -1)]
    counts = {day: 0 for day in window}
    since = utcnow() - timedelta(days=14)
    timestamps = db.scalars(select(Recording.created_at).where(owner, Recording.created_at >= since)).all()
    for stamp in timestamps:
        key = stamp.date().isoformat()
        if key in counts:
            counts[key] += 1

    return DashboardResponse(
        total_recordings=total,
        total_audio_seconds=seconds,
        total_summaries=summary_count,
        total_notes=note_count,
        estimated_time_saved_seconds=saved * 0.5,
        processing_count=processing,
        recordings_by_type=[TypeCount(recording_type=row[0], count=int(row[1])) for row in type_rows],
        uploads_by_day=[DayCount(date=day, count=counts[day]) for day in window],
        recent_recordings=[RecordingOut.model_validate(item) for item in recent],
        recent_activity=sorted(
            [
                *[
                    ActivityItem(id=item.id, message=f"Uploaded “{item.title}”", created_at=item.created_at)
                    for item in recent
                ],
                *[
                    ActivityItem(id=item.id, message=f"Finished “{item.title}”", created_at=item.updated_at)
                    for item in finished
                ],
            ],
            key=lambda item: item.created_at,
            reverse=True,
        )[:8],
    )
