from __future__ import annotations

import json
import random
from dataclasses import dataclass

from app.ml.inference import classify_discourse, classify_topic, importance_score
from app.services.textutil import definition_parts, find_assignee, find_deadline, split_sentences

TOPIC_TITLES = {
    "introduction": "Introduction",
    "theory": "Theory",
    "definition": "Definitions",
    "example": "Examples",
    "discussion": "Discussion",
    "question_and_answer": "Questions",
    "conclusion": "Conclusion",
}


@dataclass
class DraftSegment:
    start: float
    end: float
    text: str
    confidence: float | None
    speaker_index: int
    topic: str
    discourse: str


@dataclass
class DraftChapter:
    title: str
    topic: str
    start: float
    end: float
    summary: str
    segment_indexes: list[int]


def label_segments(chunks: list, speaker_indexes: list[int]) -> list[DraftSegment]:
    labeled: list[DraftSegment] = []
    for chunk, speaker_index in zip(chunks, speaker_indexes, strict=True):
        topic, _topic_confidence = classify_topic(chunk.text)
        discourse, _discourse_confidence = classify_discourse(chunk.text)
        labeled.append(
            DraftSegment(chunk.start, chunk.end, chunk.text, chunk.confidence, speaker_index, topic, discourse)
        )
    _smooth_topics(labeled)
    return labeled


def _smooth_topics(segments: list[DraftSegment]) -> None:
    topics = [segment.topic for segment in segments]
    for index in range(1, len(topics) - 1):
        if topics[index - 1] == topics[index + 1] and topics[index] != topics[index - 1]:
            topics[index] = topics[index - 1]
    for segment, topic in zip(segments, topics, strict=True):
        segment.topic = topic


def build_chapters(segments: list[DraftSegment]) -> list[DraftChapter]:
    if not segments:
        return []
    ranges: list[tuple[int, int]] = []
    start = 0
    for index in range(1, len(segments) + 1):
        gap = 0.0
        if index < len(segments):
            gap = segments[index].start - segments[index - 1].end
        topic_changed = index < len(segments) and segments[index].topic != segments[start].topic
        if index == len(segments) or topic_changed or gap > 45:
            ranges.append((start, index))
            start = index
    chapters: list[DraftChapter] = []
    for start, end in ranges:
        group = segments[start:end]
        topic = group[0].topic
        title = TOPIC_TITLES.get(topic, "Section")
        if sum(1 for chapter in chapters if chapter.topic == topic):
            title = f"{title}: {group[0].text[:48].rstrip()}"
        summary = " ".join(segment.text for segment in group[:3])
        chapters.append(DraftChapter(title, topic, group[0].start, group[-1].end, summary, list(range(start, end))))
    return chapters


def _ranked_sentences(segments: list[DraftSegment]) -> list[tuple[float, DraftSegment, str]]:
    ranked: list[tuple[float, DraftSegment, str]] = []
    for segment in segments:
        discourse, confidence = classify_discourse(segment.text)
        weight = {"definition": 1.3, "decision": 1.25, "action_item": 1.15, "question": 1.05}.get(discourse, 1.0)
        for sentence in split_sentences(segment.text):
            score = importance_score(sentence) * weight * max(confidence, 0.4)
            ranked.append((score, segment, sentence))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return ranked


def _unique_in_order(ranked: list[tuple[float, DraftSegment, str]], limit: int) -> list[str]:
    chosen = sorted(ranked[:limit], key=lambda item: item[1].start)
    seen: set[str] = set()
    sentences: list[str] = []
    for _score, _segment, sentence in chosen:
        key = sentence.lower()
        if key in seen:
            continue
        seen.add(key)
        sentences.append(sentence)
    return sentences


_EMPTY_SECTION = "None noted in this section."


def _lines_labeled(segments: list[DraftSegment], label: str) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    for segment in segments:
        for sentence in split_sentences(segment.text):
            name, confidence = classify_discourse(sentence)
            if name != label or confidence < 0.5:
                continue
            key = sentence.lower()
            if key in seen:
                continue
            seen.add(key)
            found.append(sentence)
    return found


def _section(title: str, lines: list[str]) -> str:
    body = "\n".join(f"- {line}" for line in lines) if lines else _EMPTY_SECTION
    return f"## {title}\n{body}"


def notes_markdown(
    title: str | None,
    overview: list[str],
    key_points: list[str],
    decisions: list[str],
    actions: list[str],
    questions: list[str],
) -> str:
    """The meeting-notes layout. A section with nothing in it says so instead of being filled in."""
    heading = f"# {title.strip()}" if title and title.strip() else ""
    return "\n\n".join(
        [
            heading,
            _section("Overview", overview),
            _section("Key points", key_points),
            _section("Decisions", decisions),
            _section("Action items", actions),
            _section("Questions", questions),
        ]
    ).strip()


def build_summaries(
    segments: list[DraftSegment],
    chapters: list[DraftChapter],
    title: str | None = None,
) -> dict[str, str]:
    """Meeting notes laid out like Meetily's report, using only spoken lines.

    A section with nothing to support it stays empty instead of being filled in.
    """
    ranked = _ranked_sentences(segments)
    short = _unique_in_order(ranked, 3)
    decisions = _lines_labeled(segments, "decision")
    actions = _lines_labeled(segments, "action_item")
    questions = _lines_labeled(segments, "question")
    overview: list[str] = []
    for segment in segments[:2]:
        sentence = next(iter(split_sentences(segment.text)), "")
        if sentence and sentence.lower() not in {item.lower() for item in overview}:
            overview.append(sentence)
    if not overview:
        overview = short[:2]
    used = {line.lower() for line in decisions + actions + questions + overview}
    key_points = [
        line
        for line in _unique_in_order(ranked, 8)
        if line.lower() not in used and len(line.split()) >= 8
    ][:5]
    notes = notes_markdown(title, overview, key_points, decisions, actions, questions)
    detailed_lines: list[str] = []
    for chapter in chapters:
        group = [segments[index] for index in chapter.segment_indexes]
        sentences = _unique_in_order(_ranked_sentences(group), 3)
        if not sentences:
            continue
        detailed_lines.append(f"{chapter.title}\n" + " ".join(sentences))
    return {
        "short": " ".join(short) if short else " ".join(segment.text for segment in segments[:2]),
        "executive": notes,
        "detailed": "\n\n".join(detailed_lines) if detailed_lines else " ".join(segment.text for segment in segments),
    }


def build_actions(segments: list[DraftSegment], speaker_names: dict[int, str]) -> list[dict]:
    items: list[dict] = []
    seen: set[str] = set()
    for segment in segments:
        speaker_name = speaker_names.get(segment.speaker_index)
        for sentence in split_sentences(segment.text):
            label, confidence = classify_discourse(sentence)
            if label != "action_item" or confidence < 0.45:
                continue
            key = sentence.lower()
            if key in seen:
                continue
            seen.add(key)
            items.append(
                {
                    "task": sentence,
                    "assignee": find_assignee(sentence, speaker_name),
                    "deadline_text": find_deadline(sentence),
                    "confidence": confidence,
                    "source_text": sentence,
                    "start": segment.start,
                }
            )
    return items


def build_study_material(recording_type: str, segments: list[DraftSegment]) -> tuple[list[dict], list[dict], list[dict]]:
    notes: list[dict] = []
    questions: list[dict] = []
    cards: list[dict] = []
    definition_sentences: list[str] = []
    for segment in segments:
        for sentence in split_sentences(segment.text):
            label, confidence = classify_discourse(sentence)
            if label == "decision" and confidence >= 0.45:
                notes.append(
                    {
                        "heading": "Decision",
                        "content": sentence,
                        "kind": "decision",
                        "start": segment.start,
                    }
                )
            if label == "question" and confidence >= 0.45:
                questions.append(
                    {
                        "kind": "spoken",
                        "prompt": sentence,
                        "choices": None,
                        "answer": None,
                        "source_text": sentence,
                        "start": segment.start,
                    }
                )
            parts = definition_parts(sentence)
            if parts and (label == "definition" or segment.topic == "definition"):
                term, meaning = parts
                definition_sentences.append(sentence)
                notes.append(
                    {
                        "heading": term[:180],
                        "content": sentence,
                        "kind": "definition",
                        "start": segment.start,
                    }
                )
                if recording_type in {"lecture", "seminar"}:
                    cards.append({"front": f"What does the recording say about {term}?", "back": meaning, "source_text": sentence})
            elif segment.topic == "example" and recording_type in {"lecture", "seminar"}:
                notes.append(
                    {
                        "heading": "Example",
                        "content": sentence,
                        "kind": "example",
                        "start": segment.start,
                    }
                )
    if recording_type in {"lecture", "seminar"} and len(definition_sentences) >= 3:
        for index, correct in enumerate(definition_sentences[:6]):
            distractors = [item for item_index, item in enumerate(definition_sentences) if item_index != index]
            if len(distractors) < 2:
                continue
            chosen = distractors[:2]
            choices = [correct, *chosen]
            random.Random(index).shuffle(choices)
            questions.append(
                {
                    "kind": "mcq",
                    "prompt": "Which statement is taken from this recording?",
                    "choices": choices,
                    "answer": correct,
                    "source_text": correct,
                    "start": None,
                }
            )
    return notes, questions, cards


def dumps_choices(choices: list[str] | None) -> str | None:
    if choices is None:
        return None
    return json.dumps(choices)
