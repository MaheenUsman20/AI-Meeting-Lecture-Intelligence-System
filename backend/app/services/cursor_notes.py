"""Chapters, summaries, notes and study material written by Cursor from the transcript.

Cursor only ever sees the transcript text. Every item it returns has to point
at a spoken line, and names or deadlines that are not in the transcript are
dropped, so nothing here can add a fact the recording does not contain.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass

from app.services.cursor_llm import ask_cursor
from app.services.intelligence import DraftChapter, DraftSegment, notes_markdown

_MAX_TRANSCRIPT_CHARS = 150_000
_WAIT_SECONDS = 300
_MAX_CHAPTERS = 12
_NOTE_KINDS = {"definition", "key point", "example", "decision"}
_STUDY_TYPES = {"lecture", "seminar"}

_INSTRUCTIONS = """You are given the transcript of one recording ({kind}). Each line is: line number, [time], spoken text.
Write the notes for it using only what the transcript says. This works for any subject.

Rules:
- Do not add facts, names, dates or numbers that are not in the transcript.
- If a section has nothing to support it, return an empty list for it.
- "line" and "first_line" are line numbers from the transcript that support the item.
- "assignee" and "deadline" must be the exact words spoken, or null when none were spoken.
- Write in the language of the transcript.
- Do not use tools, run commands, or create files.
- Reply with one JSON object only. No markdown, no code fence, no text before or after it.

JSON shape:
{{
  "short_summary": "two or three sentences",
  "overview": ["one or two sentences on what the recording covers"],
  "key_points": ["up to 6 main points"],
  "decisions": ["decisions the speakers state"],
  "action_items": [{{"task": "...", "assignee": null, "deadline": null, "line": 1}}],
  "questions": [{{"question": "a question a speaker asks", "line": 1}}],
  "chapters": [{{"title": "short title", "first_line": 1, "summary": "one or two sentences"}}],
  "study_notes": [{{"heading": "...", "content": "...", "kind": "definition | key point | example | decision", "line": 1}}],
  "flashcards": [{{"front": "question", "back": "answer", "line": 1}}],
  "quiz": [{{"question": "...", "choices": ["...", "...", "...", "..."], "answer": "one of the choices, word for word", "line": 1}}]
}}

Chapters: 1 to 8, in order, the first one starting at line 1, each starting where the subject changes.
Study notes: up to 10. Flashcards: up to 8. Quiz: up to 5 multiple-choice questions with one correct choice.
{study_rule}

Transcript:
{transcript}"""


@dataclass
class CursorNotes:
    chapters: list[DraftChapter]
    summaries: dict[str, str]
    actions: list[dict]
    notes: list[dict]
    questions: list[dict]
    cards: list[dict]


def _clock(seconds: float) -> str:
    whole = int(seconds)
    return f"{whole // 60}:{whole % 60:02d}"


def _text(value: object) -> str:
    return " ".join(value.split()) if isinstance(value, str) else ""


def _texts(value: object, limit: int) -> list[str]:
    if not isinstance(value, list):
        return []
    return [text for text in (_text(item) for item in value) if text][:limit]


def _dicts(value: object, limit: int) -> list[dict]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)][:limit]


def _index(value: object, count: int) -> int | None:
    """Turn a 1-based transcript line number into a list index, or None when it is not a real line."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value - 1 if 1 <= value <= count else None


def _spoken(value: object, transcript: str) -> str | None:
    """Keep a name or deadline only when those words are in the transcript."""
    text = _text(value)
    return text[:120] if text and text.lower() in transcript else None


def _json_object(reply: str) -> dict | None:
    start, end = reply.find("{"), reply.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        loaded = json.loads(reply[start : end + 1])
    except json.JSONDecodeError:
        return None
    return loaded if isinstance(loaded, dict) else None


def _chapters(raw: object, segments: list[DraftSegment]) -> list[DraftChapter]:
    starts: dict[int, tuple[str, str]] = {}
    for item in _dicts(raw, 40):
        index = _index(item.get("first_line"), len(segments))
        title = _text(item.get("title"))
        if index is None or not title or index in starts:
            continue
        starts[index] = (title, _text(item.get("summary")))
    ordered = sorted(starts)[:_MAX_CHAPTERS]
    chapters: list[DraftChapter] = []
    for position, first in enumerate(ordered):
        # Chapters cover every line: the first starts at the top and each runs to the next.
        begin = 0 if position == 0 else first
        end = ordered[position + 1] if position + 1 < len(ordered) else len(segments)
        group = segments[begin:end]
        title, summary = starts[first]
        topic = Counter(segment.topic for segment in group).most_common(1)[0][0]
        chapters.append(
            DraftChapter(
                title[:200],
                topic,
                group[0].start,
                group[-1].end,
                summary or " ".join(segment.text for segment in group[:3]),
                list(range(begin, end)),
            )
        )
    return chapters


def _actions(raw: object, segments: list[DraftSegment], transcript: str) -> list[dict]:
    items: list[dict] = []
    for item in _dicts(raw, 30):
        index = _index(item.get("line"), len(segments))
        task = _text(item.get("task"))
        if index is None or not task:
            continue
        items.append(
            {
                "task": task,
                "assignee": _spoken(item.get("assignee"), transcript),
                "deadline_text": _spoken(item.get("deadline"), transcript),
                "confidence": 0.0,
                "source_text": segments[index].text,
                "start": segments[index].start,
            }
        )
    return items


def _action_line(item: dict) -> str:
    extra = [value for value in (item["assignee"], item["deadline_text"]) if value]
    return f"{item['task']} ({', '.join(extra)})" if extra else item["task"]


def _study_notes(raw: object, segments: list[DraftSegment]) -> list[dict]:
    notes: list[dict] = []
    for item in _dicts(raw, 10):
        index = _index(item.get("line"), len(segments))
        heading, content = _text(item.get("heading")), _text(item.get("content"))
        if index is None or not heading or not content:
            continue
        kind = _text(item.get("kind")).lower()
        notes.append(
            {
                "heading": heading[:200],
                "content": content,
                "kind": kind if kind in _NOTE_KINDS else "key point",
                "start": segments[index].start,
            }
        )
    return notes


def _spoken_questions(raw: object, segments: list[DraftSegment]) -> list[dict]:
    questions: list[dict] = []
    for item in _dicts(raw, 20):
        index = _index(item.get("line"), len(segments))
        prompt = _text(item.get("question"))
        if index is None or not prompt:
            continue
        questions.append(
            {
                "kind": "spoken",
                "prompt": prompt,
                "choices": None,
                "answer": None,
                "source_text": segments[index].text,
                "start": segments[index].start,
            }
        )
    return questions


def _quiz(raw: object, segments: list[DraftSegment]) -> list[dict]:
    questions: list[dict] = []
    for item in _dicts(raw, 5):
        index = _index(item.get("line"), len(segments))
        prompt, answer = _text(item.get("question")), _text(item.get("answer"))
        choices = _texts(item.get("choices"), 5)
        if index is None or not prompt or len(set(choices)) < 2 or answer not in choices:
            continue
        questions.append(
            {
                "kind": "mcq",
                "prompt": prompt,
                "choices": choices,
                "answer": answer,
                "source_text": segments[index].text,
                "start": segments[index].start,
            }
        )
    return questions


def _cards(raw: object, segments: list[DraftSegment]) -> list[dict]:
    cards: list[dict] = []
    for item in _dicts(raw, 8):
        index = _index(item.get("line"), len(segments))
        front, back = _text(item.get("front")), _text(item.get("back"))
        if index is None or not front or not back:
            continue
        cards.append({"front": front, "back": back, "source_text": segments[index].text})
    return cards


def notes_from_reply(
    reply: str,
    title: str | None,
    recording_type: str,
    segments: list[DraftSegment],
) -> CursorNotes | None:
    """Check Cursor's reply and turn it into rows. None means the reply is not usable."""
    data = _json_object(reply)
    if data is None:
        return None
    short = _text(data.get("short_summary"))
    chapters = _chapters(data.get("chapters"), segments)
    if not short or not chapters:
        return None
    transcript = " ".join(segment.text for segment in segments).lower()
    actions = _actions(data.get("action_items"), segments, transcript)
    spoken = _spoken_questions(data.get("questions"), segments)
    notes = notes_markdown(
        title,
        _texts(data.get("overview"), 3),
        _texts(data.get("key_points"), 6),
        _texts(data.get("decisions"), 10),
        [_action_line(item) for item in actions],
        [item["prompt"] for item in spoken],
    )
    study = recording_type in _STUDY_TYPES
    return CursorNotes(
        chapters=chapters,
        summaries={
            "short": short,
            "executive": notes,
            "detailed": "\n\n".join(f"{chapter.title}\n{chapter.summary}" for chapter in chapters),
        },
        actions=actions,
        notes=_study_notes(data.get("study_notes"), segments),
        questions=spoken + (_quiz(data.get("quiz"), segments) if study else []),
        cards=_cards(data.get("flashcards"), segments) if study else [],
    )


def write_notes(title: str | None, recording_type: str, segments: list[DraftSegment]) -> CursorNotes | None:
    """Ask Cursor for the notes. None means the caller should build them on this computer instead."""
    if not segments:
        return None
    lines = [f"{number} [{_clock(segment.start)}] {segment.text}" for number, segment in enumerate(segments, start=1)]
    transcript = "\n".join(lines)
    if len(transcript) > _MAX_TRANSCRIPT_CHARS:
        return None
    study_rule = (
        ""
        if recording_type in _STUDY_TYPES
        else 'This is not a lecture, so return empty lists for "flashcards" and "quiz".'
    )
    prompt = _INSTRUCTIONS.format(kind=recording_type, study_rule=study_rule, transcript=transcript)
    reply = ask_cursor(prompt, _WAIT_SECONDS)
    if reply is None:
        return None
    return notes_from_reply(reply, title, recording_type, segments)
