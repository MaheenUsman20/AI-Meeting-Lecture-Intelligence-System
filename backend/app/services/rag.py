from __future__ import annotations

import json
import re
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge import Conversation, ConversationMessage, Embedding, Speaker, TranscriptSegment
from app.models.recording import Recording
from app.models.user import User
from app.services.embeddings import cosine, cutoff_for, embed_query, vector_from_json
from app.services.cursor_llm import explain_from_lines
from app.services.storage_service import absolute_storage_path


@dataclass
class SearchHit:
    recording_id: UUID
    recording_title: str
    recording_type: str
    segment_id: UUID
    start_seconds: float
    end_seconds: float
    text: str
    speaker: str | None
    score: float | None


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def keyword_search(
    db: Session,
    user: User,
    query: str,
    *,
    recording_id: UUID | None = None,
    recording_type: str | None = None,
    limit: int = 20,
) -> list[SearchHit]:
    pattern = f"%{_escape(query.strip())}%"
    filters = [Recording.owner_id == user.id, TranscriptSegment.text.ilike(pattern, escape="\\")]
    if recording_id is not None:
        filters.append(Recording.id == recording_id)
    if recording_type:
        filters.append(Recording.recording_type == recording_type)
    rows = db.execute(
        select(TranscriptSegment, Recording, Speaker)
        .join(Recording, Recording.id == TranscriptSegment.recording_id)
        .outerjoin(Speaker, Speaker.id == TranscriptSegment.speaker_id)
        .where(*filters)
        .order_by(TranscriptSegment.start_seconds)
        .limit(limit)
    ).all()
    return [
        SearchHit(
            recording.id,
            recording.title,
            recording.recording_type,
            segment.id,
            segment.start_seconds,
            segment.end_seconds,
            segment.text,
            speaker.display_name if speaker else None,
            None,
        )
        for segment, recording, speaker in rows
    ]


def semantic_search(
    db: Session,
    user: User,
    query: str,
    *,
    recording_id: UUID | None = None,
    recording_type: str | None = None,
    limit: int = 8,
) -> list[SearchHit]:
    filters = [Recording.owner_id == user.id]
    if recording_id is not None:
        filters.append(Recording.id == recording_id)
    if recording_type:
        filters.append(Recording.recording_type == recording_type)
    rows = db.execute(
        select(Embedding, TranscriptSegment, Recording, Speaker)
        .join(TranscriptSegment, TranscriptSegment.id == Embedding.segment_id)
        .join(Recording, Recording.id == Embedding.recording_id)
        .outerjoin(Speaker, Speaker.id == TranscriptSegment.speaker_id)
        .where(*filters)
    ).all()
    if not rows:
        return []
    query_vectors: dict[tuple[str, str], list[float]] = {}
    scored: list[SearchHit] = []
    for embedding, segment, recording, speaker in rows:
        key = (embedding.model_name, str(recording.id) if embedding.model_name == "tfidf" else "*")
        if key not in query_vectors:
            vectorizer = absolute_storage_path(recording.storage_key).parent / "tfidf.pkl"
            query_vectors[key] = embed_query(query, embedding.model_name, vectorizer)
        score = cosine(query_vectors[key], vector_from_json(embedding.vector_json))
        scored.append(
            SearchHit(
                recording.id,
                recording.title,
                recording.recording_type,
                segment.id,
                segment.start_seconds,
                segment.end_seconds,
                segment.text,
                speaker.display_name if speaker else None,
                score,
            )
        )
    scored.sort(key=lambda hit: hit.score or 0.0, reverse=True)
    return scored[:limit]


_STOPWORDS = {
    "the",
    "a",
    "an",
    "is",
    "of",
    "to",
    "and",
    "what",
    "how",
    "does",
    "do",
    "did",
    "in",
    "on",
    "for",
    "about",
    "this",
    "that",
    "with",
    "from",
    "are",
    "was",
    "were",
    "who",
    "why",
    "when",
    "where",
    "which",
    "whose",
    "whom",
}


def _clock(seconds: float) -> str:
    total = max(0, int(seconds))
    return f"{total // 60}:{total % 60:02d}"


def _content_words(question: str) -> list[str]:
    words: list[str] = []
    for word in re.findall(r"[a-z0-9']+", question.lower()):
        if word in _STOPWORDS:
            continue
        if any(char.isdigit() for char in word) or len(word) > 2:
            words.append(word)
    return words


def _numbers(question: str) -> list[str]:
    return re.findall(r"\d+", question.lower())


def _has_term(text: str, term: str) -> bool:
    return re.search(rf"\b{re.escape(term)}\b", text.lower()) is not None


def _covers(question: str, text: str) -> bool:
    """A line can answer the question only when it contains the asked numbers and a content word."""
    numbers = _numbers(question)
    if numbers and not all(_has_term(text, number) for number in numbers):
        return False
    words = [word for word in _content_words(question) if not any(char.isdigit() for char in word)]
    if not words:
        return True
    return any(_has_term(text, word) for word in words)


def _stem(word: str) -> str:
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        return word[:-1]
    return word


def _terms(text: str) -> set[str]:
    return {_stem(word) for word in _content_words(text)}


def _focus_queries(question: str) -> list[str]:
    queries: list[str] = []
    lower = question.lower()
    for match in re.finditer(r"\bpin\s+(\d+)\b", lower):
        queries.append(f"pin {match.group(1)}")
    for number in _numbers(question):
        if not any(number in query for query in queries):
            queries.append(number)
    for word in _terms(question):
        if any(word in query for query in queries):
            continue
        queries.append(word)
    return queries[:6]


def _transcript_hits(db: Session, recording: Recording) -> list[SearchHit]:
    rows = db.execute(
        select(TranscriptSegment, Speaker)
        .outerjoin(Speaker, Speaker.id == TranscriptSegment.speaker_id)
        .where(TranscriptSegment.recording_id == recording.id)
        .order_by(TranscriptSegment.start_seconds)
    ).all()
    return [
        SearchHit(
            recording.id,
            recording.title,
            recording.recording_type,
            segment.id,
            segment.start_seconds,
            segment.end_seconds,
            segment.text,
            speaker.display_name if speaker else None,
            None,
        )
        for segment, speaker in rows
    ]


def _transcript_for_model(question: str, hits: list[SearchHit]) -> list[str]:
    """The whole transcript, unless it is too long to send in one question."""
    formatted = [f"[{_clock(hit.start_seconds)}] {hit.text}" for hit in hits]
    if sum(len(line) for line in formatted) <= 120_000:
        return formatted
    wanted = _terms(question)
    chosen: set[int] = set()
    for index, hit in enumerate(hits):
        if wanted & _terms(hit.text):
            chosen.update(range(max(0, index - 1), min(len(hits), index + 2)))
    if not chosen:
        return formatted[:80]
    return [formatted[index] for index in sorted(chosen)]


def _support(question: str, answer: str, hits: list[SearchHit]) -> list[SearchHit]:
    wanted = _terms(question) | _terms(answer)
    scored = [(len(wanted & _terms(hit.text)), hit) for hit in hits]
    scored.sort(key=lambda item: (-item[0], item[1].start_seconds))
    chosen = [hit for score, hit in scored if score > 0][:4]
    return sorted(chosen, key=lambda hit: hit.start_seconds)


def _rank(question: str, hits: list[SearchHit]) -> list[SearchHit]:
    words = _content_words(question)

    def score(hit: SearchHit) -> tuple[int, float]:
        total = 0
        for word in words:
            if _has_term(hit.text, word):
                total += 5 if any(char.isdigit() for char in word) else 1
        return total, hit.score or 0.0

    return sorted(hits, key=score, reverse=True)


def _direct_answer(text: str) -> str:
    """Restate the spoken line as a direct answer, using only words from that line."""
    cleaned = " ".join(text.split()).strip()
    defined = re.match(r"(.+?)\s+is defined as\s+(.+)", cleaned, flags=re.IGNORECASE)
    if defined:
        subject = defined.group(1).strip()
        meaning = defined.group(2).strip().rstrip(".")
        return f"{subject} is {meaning}."
    body = re.sub(r"^(now|so|then|also)\s+", "", cleaned, flags=re.IGNORECASE)
    clauses: list[str] = []
    for part in re.split(r"\s+and\s+", body, flags=re.IGNORECASE):
        part = part.strip(" ,.")
        match = re.search(r"(?:connect|connected|place)\s+(.+?)\s+to\s+(.+)$", part, flags=re.IGNORECASE)
        if match is None and clauses:
            match = re.search(r"^(.+?)\s+to\s+(.+)$", part, flags=re.IGNORECASE)
        if match is None:
            continue
        left = re.sub(r"^(a|an|the)\s+", "", match.group(1).strip(), flags=re.IGNORECASE)
        right = match.group(2).strip().rstrip(".")
        if not left or not right:
            continue
        clauses.append(f"{left[:1].upper()}{left[1:]} is connected to {right}.")
    if clauses:
        return " ".join(clauses)
    if cleaned and cleaned[-1] not in ".!?":
        cleaned += "."
    return cleaned


def _quoted_lines(hits: list[SearchHit]) -> tuple[str, list[dict]]:
    """Quote the spoken lines under the explanation."""
    lines = [f"At {_clock(hit.start_seconds)} the recording says: {hit.text}" for hit in hits]
    citations = [
        {
            "segment_id": str(hit.segment_id),
            "recording_id": str(hit.recording_id),
            "start_seconds": hit.start_seconds,
            "text": hit.text,
            "score": hit.score,
        }
        for hit in hits
    ]
    return "\n\n".join(lines), citations


def _retrieved(db: Session, user: User, recording: Recording, question: str) -> list[SearchHit]:
    hits = semantic_search(db, user, question, recording_id=recording.id, limit=8)
    model_name = "tfidf"
    if hits:
        embedding = db.scalar(select(Embedding.model_name).where(Embedding.recording_id == recording.id).limit(1))
        model_name = embedding or "tfidf"
    cutoff = cutoff_for(model_name)
    strong = [hit for hit in hits if (hit.score or 0.0) >= cutoff and _covers(question, hit.text)]
    if not strong and _content_words(question):
        seen: set[UUID] = set()
        keyword_hits: list[SearchHit] = []
        for query in _focus_queries(question):
            for hit in keyword_search(db, user, query, recording_id=recording.id, limit=20):
                if hit.segment_id in seen or not _covers(question, hit.text):
                    continue
                seen.add(hit.segment_id)
                keyword_hits.append(hit)
        strong = keyword_hits
    return _rank(question, strong)[:4]


def answer_from_recording(db: Session, user: User, recording: Recording, question: str, conversation_id: UUID | None):
    """Answer from the whole transcript of this recording, whatever the subject is."""
    transcript = _transcript_hits(db, recording)
    refusal = "The recording does not contain enough information to answer that."
    explained = explain_from_lines(question, _transcript_for_model(question, transcript)) if transcript else None
    if not transcript or (explained is not None and "does not contain enough information" in explained.lower()):
        content = refusal
        citations: list[dict] = []
    elif explained:
        support = _support(question, explained, transcript) or _retrieved(db, user, recording, question)
        if support:
            quotes, citations = _quoted_lines(support)
            content = f"{explained}\n\nFrom the transcript:\n{quotes}"
        else:
            content = explained
            citations = []
    else:
        strong = _retrieved(db, user, recording, question)
        if not strong:
            content = refusal
            citations = []
        else:
            quotes, citations = _quoted_lines(strong)
            content = f"{_direct_answer(strong[0].text)}\n\nFrom the transcript:\n{quotes}"
    conversation = _conversation(db, user, recording, conversation_id)
    db.add(ConversationMessage(conversation_id=conversation.id, role="user", content=question))
    db.add(
        ConversationMessage(
            conversation_id=conversation.id,
            role="assistant",
            content=content,
            citations_json=json.dumps(citations),
        )
    )
    db.flush()
    return conversation, content, citations


def _conversation(db: Session, user: User, recording: Recording, conversation_id: UUID | None) -> Conversation:
    from app.core.exceptions import AppError

    if conversation_id is not None:
        conversation = db.get(Conversation, conversation_id)
        if conversation is None or conversation.user_id != user.id or conversation.recording_id != recording.id:
            raise AppError(404, "Conversation not found.")
        return conversation
    conversation = Conversation(user_id=user.id, recording_id=recording.id)
    db.add(conversation)
    db.flush()
    return conversation

