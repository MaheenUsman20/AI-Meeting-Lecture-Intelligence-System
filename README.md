# MindScribe AI

Turn a lecture or meeting recording into a transcript, chapters, a summary, study notes, and action items. Answers stay inside what was said.

## What it does

- Accounts, a private library, and playback
- Process a recording in the background, then leave and come back
- Transcript with speaker labels you can rename
- Chapters, extractive summaries, study notes, flashcards, and questions taken from the transcript
- Action items only when the recording states them, including an assignee or deadline only when those words are present
- Keyword and semantic search
- Ask a question and get transcript sentences with timestamps, or a clear “not in the recording”
- Export TXT, PDF, and CSV

Speech recognition uses the published Whisper small model on CPU. Repeated lines are dropped, and Ask AI quotes the spoken lines instead of writing its own. The topic, discourse, and importance classifiers are trained in this repo. Summaries are sentences from the transcript, so the app does not invent facts.

## Run it

Requirements: Docker, Python 3.12, Node.js, FFmpeg.

```powershell
docker compose up -d
cd backend
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe ..\ml\training\train_classifiers.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. API docs: http://localhost:8000/docs.

PostgreSQL is published on port **5434**. Redis is on 6379. The API starts one background worker, so you do not need a separate Celery process. The first Process click downloads the Whisper tiny model.

Password reset links are written to the API log.

## Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest
```

Pipeline tests use a stand-in transcript so they do not download Whisper.
