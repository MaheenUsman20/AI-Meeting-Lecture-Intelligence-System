from uuid import UUID

from fastapi.testclient import TestClient

from app.services.speech import SpokenChunk, vocabulary_hint
from tests.test_auth import auth_header, register, silent_wav


def _chunks(_path, hint=None):
    return "en", [
        SpokenChunk(0.0, 4.0, "Today we will study photosynthesis and how plants store energy.", 0.9),
        SpokenChunk(4.0, 9.0, "Photosynthesis is defined as the process that converts light into chemical energy.", 0.92),
        SpokenChunk(9.0, 14.0, "For example, a leaf produces glucose when it receives sunlight.", 0.88),
        SpokenChunk(14.0, 19.0, "Alex will send the lab report by Friday.", 0.86),
        SpokenChunk(19.0, 24.0, "In summary, plants capture light and store it as sugar.", 0.9),
    ]


def _copy_wav(source, dest):
    dest.write_bytes(source.read_bytes())


def test_pipeline_search_ask_and_isolation(client: TestClient, monkeypatch):
    monkeypatch.setattr("app.services.pipeline.transcribe", _chunks)
    monkeypatch.setattr("app.services.pipeline.extract_wav", _copy_wav)
    owner = register(client, email="owner-pipeline@example.com")
    other = register(client, email="other-pipeline@example.com", name="Other Person")
    headers = auth_header(owner["access_token"])
    uploaded = client.post(
        "/api/v1/recordings/upload",
        headers=headers,
        data={"title": "Plant lecture", "recording_type": "lecture", "consent": "true"},
        files={"file": ("plants.wav", silent_wav(), "audio/wav")},
    )
    assert uploaded.status_code == 201, uploaded.text
    recording_id = uploaded.json()["id"]

    processed = client.post(f"/api/v1/recordings/{recording_id}/process", headers=headers)
    assert processed.status_code == 200, processed.text
    assert processed.json()["status"] == "completed"

    transcript = client.get(f"/api/v1/recordings/{recording_id}/transcript", headers=headers)
    assert transcript.status_code == 200
    assert any("photosynthesis" in row["text"].lower() for row in transcript.json())

    hidden = client.get(
        f"/api/v1/recordings/{recording_id}/transcript",
        headers=auth_header(other["access_token"]),
    )
    assert hidden.status_code == 404

    summaries = client.get(f"/api/v1/recordings/{recording_id}/summaries", headers=headers)
    assert summaries.status_code == 200
    combined = " ".join(item["content"] for item in summaries.json()).lower()
    assert "photosynthesis" in combined or "glucose" in combined or "sugar" in combined
    notes = next(item["content"] for item in summaries.json() if item["kind"] == "executive")
    assert "## Action items" in notes
    assert "Alex will send the lab report by Friday." in notes
    assert "## Questions" in notes
    assert "None noted in this section." in notes

    actions = client.get(f"/api/v1/recordings/{recording_id}/action-items", headers=headers)
    assert actions.status_code == 200
    assert any(item["assignee"] == "Alex" and item["deadline_text"] == "Friday" for item in actions.json())

    found = client.get("/api/v1/search", headers=headers, params={"q": "glucose", "mode": "keyword"})
    assert found.status_code == 200
    assert found.json()[0]["recording_id"] == recording_id

    answer = client.post(
        "/api/v1/ask",
        headers=headers,
        json={"recording_id": recording_id, "question": "What is photosynthesis?"},
    )
    assert answer.status_code == 200, answer.text
    body = answer.json()
    assert "photosynthesis" in body["answer"].lower()
    assert body["citations"]

    missing = client.post(
        "/api/v1/ask",
        headers=headers,
        json={"recording_id": recording_id, "question": "What is the capital of France?"},
    )
    assert missing.status_code == 200
    assert "does not contain" in missing.json()["answer"]

    exported = client.get(
        f"/api/v1/recordings/{recording_id}/export",
        headers=headers,
        params={"format": "txt"},
    )
    assert exported.status_code == 200
    assert b"photosynthesis" in exported.content.lower()


def test_job_cut_off_by_a_restart_can_be_run_again(client: TestClient, monkeypatch):
    from app.core.database import get_db
    from app.main import app
    from app.models import ProcessingJob
    from app.services.pipeline import INTERRUPTED_MESSAGE, fail_interrupted

    monkeypatch.setattr("app.services.pipeline.transcribe", _chunks)
    monkeypatch.setattr("app.services.pipeline.extract_wav", _copy_wav)
    headers = auth_header(register(client, email="restart@example.com")["access_token"])
    uploaded = client.post(
        "/api/v1/recordings/upload",
        headers=headers,
        data={"title": "Plant lecture", "recording_type": "lecture", "consent": "true"},
        files={"file": ("plants.wav", silent_wav(), "audio/wav")},
    )
    recording_id = uploaded.json()["id"]

    # A job that was mid-transcription when the server went down.
    sessions = app.dependency_overrides[get_db]()
    db = next(sessions)
    db.add(ProcessingJob(recording_id=UUID(recording_id), status="transcribing", stage="transcribing", progress=30))
    db.commit()
    assert fail_interrupted(db) == 1
    sessions.close()

    job = client.get(f"/api/v1/recordings/{recording_id}/job", headers=headers).json()
    assert job["status"] == "failed"
    assert job["error_message"] == INTERRUPTED_MESSAGE
    again = client.post(f"/api/v1/recordings/{recording_id}/process", headers=headers)
    assert again.status_code == 200, again.text
    assert again.json()["status"] == "completed"


def test_audio_pieces_cut_in_a_pause_and_lose_nothing(tmp_path):
    import wave

    import numpy as np

    from app.services.speech import audio_pieces

    rate = 16000
    tone = (np.sin(np.linspace(0, 2000, 4 * rate)) * 12000).astype(np.int16)
    tone[int(2.5 * rate) : int(2.8 * rate)] = 0  # a pause near the end of the first 3-second piece
    path = tmp_path / "tone.wav"
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(tone.tobytes())

    whole = list(audio_pieces(path, 4))
    assert len(whole) == 1 and whole[0][1].size == tone.size

    pieces = list(audio_pieces(path, 3))
    assert pieces[0][0] == 0.0
    # The first piece ends inside the pause, not at the 3-second mark.
    assert 2.5 <= pieces[1][0] <= 2.8
    # Nothing is dropped or repeated: the pieces add up to the whole recording.
    assert sum(audio.size for _start, audio in pieces) == tone.size
    joined = np.concatenate([audio for _start, audio in pieces])
    assert np.allclose(joined, tone.astype(np.float32) / 32768.0)
    # Each piece starts where the one before it ended.
    assert pieces[1][0] == pieces[0][1].size / rate


def test_pin_question_is_explained_from_the_spoken_line():
    from app.services.rag import _covers, _direct_answer, _focus_queries

    question = "which is pin 16"
    spoken = "Now connect pin 16 of the 4017 IC to positive rail and pin 8 of the IC to negative rail."
    other = "Now place a breadboard connector between the output of 555 IC which is pin 3 and the clock"
    assert _focus_queries(question) == ["pin 16"]
    assert _covers(question, spoken)
    assert not _covers(question, other)
    answer = _direct_answer(spoken)
    assert "Pin 16 of the 4017 IC is connected to positive rail." in answer
    assert "Pin 8 of the IC is connected to negative rail." in answer


def test_support_lines_follow_the_answer():
    from uuid import uuid4

    from app.services.rag import SearchHit, _support, _transcript_for_model

    def hit(start: float, text: str) -> SearchHit:
        return SearchHit(uuid4(), "Demo", "lecture", uuid4(), start, start + 4, text, None, None)

    lines = [
        hit(0, "Today we start by naming the parts."),
        hit(8, "Add four coats and then stop."),
        hit(16, "Leave the work to dry overnight."),
    ]
    chosen = _support("how many coats do we add?", "Add four coats and then stop.", lines)
    assert [item.text for item in chosen] == ["Add four coats and then stop."]
    packed = " ".join(_transcript_for_model("what happens overnight?", lines))
    assert "dry overnight" in packed
    assert "four coats" in packed


def test_cursor_notes_keep_only_what_was_spoken():
    import json

    from app.services.cursor_notes import notes_from_reply
    from app.services.intelligence import DraftSegment

    segments = [
        DraftSegment(chunk.start, chunk.end, chunk.text, chunk.confidence, 0, "theory", "informational")
        for chunk in _chunks(None)[1]
    ]
    reply = "```json\n" + json.dumps(
        {
            "short_summary": "Plants turn light into sugar.",
            "overview": ["The lecture covers photosynthesis."],
            "key_points": ["Light becomes chemical energy."],
            "decisions": [],
            "action_items": [
                {"task": "Send the lab report", "assignee": "Alex", "deadline": "Friday", "line": 4},
                {"task": "Book the lab", "assignee": "Maria", "deadline": "next Tuesday", "line": 4},
                {"task": "No such line", "assignee": None, "deadline": None, "line": 99},
            ],
            "questions": [],
            "chapters": [
                {"title": "What photosynthesis is", "first_line": 2, "summary": "The definition."},
                {"title": "Wrap up", "first_line": 4, "summary": "Report and recap."},
            ],
            "study_notes": [{"heading": "Photosynthesis", "content": "Light to energy.", "kind": "definition", "line": 2}],
            "flashcards": [{"front": "What does a leaf produce?", "back": "Glucose", "line": 3}],
            "quiz": [
                {"question": "What do plants store?", "choices": ["Sugar", "Salt"], "answer": "Sugar", "line": 5},
                {"question": "Bad answer", "choices": ["A", "B"], "answer": "C", "line": 5},
            ],
        }
    ) + "\n```"
    notes = notes_from_reply(reply, "Plant lecture", "lecture", segments)
    assert notes is not None
    # Chapters cover every line, even though the first one was given as starting at line 2.
    assert [chapter.segment_indexes for chapter in notes.chapters] == [[0, 1, 2], [3, 4]]
    assert notes.summaries["short"] == "Plants turn light into sugar."
    assert "## Decisions\nNone noted in this section." in notes.summaries["executive"]
    assert "- Send the lab report (Alex, Friday)" in notes.summaries["executive"]
    # A name or deadline that was never spoken is dropped, and so is an item with no real line.
    assert [(item["assignee"], item["deadline_text"]) for item in notes.actions] == [("Alex", "Friday"), (None, None)]
    assert [item["prompt"] for item in notes.questions] == ["What do plants store?"]
    assert len(notes.cards) == 1
    assert notes_from_reply("Sorry, I cannot do that.", "Plant lecture", "lecture", segments) is None
    meeting = notes_from_reply(reply, "Plant lecture", "meeting", segments)
    assert meeting is not None and meeting.cards == [] and meeting.questions == []


def test_vocabulary_hint_keeps_part_numbers():
    hint = vocabulary_hint(
        "LED Flasher",
        "LED Chaser circuit using 555 timer + 4017 IC on Breadboard (720p, h264).mp4",
    )
    assert hint is not None
    assert "555 timer" in hint
    assert "4017 IC" in hint
    assert "h264" not in hint.lower()
    assert "720p" not in hint.lower()
