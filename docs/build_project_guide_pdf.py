"""Build a plain-language MindScribe project guide PDF."""
from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

OUT = Path(__file__).resolve().parents[1] / "docs" / "MindScribe-Project-Guide.pdf"

INK = HexColor("#152536")
MUTED = HexColor("#5B6B7C")
ACCENT = HexColor("#1F6F8B")
SOFT = HexColor("#E8F1F5")
LINE = HexColor("#D5DEE7")
CARD = HexColor("#F7FAFC")


def styles():
    base = getSampleStyleSheet()
    return {
        "cover_brand": ParagraphStyle(
            "cover_brand",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=14,
            textColor=ACCENT,
            alignment=TA_CENTER,
            spaceAfter=8,
            letterSpacing=1.2,
        ),
        "cover_title": ParagraphStyle(
            "cover_title",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=28,
            leading=34,
            textColor=INK,
            alignment=TA_CENTER,
            spaceAfter=14,
        ),
        "cover_sub": ParagraphStyle(
            "cover_sub",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=12,
            leading=18,
            textColor=MUTED,
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "h1": ParagraphStyle(
            "h1",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=INK,
            spaceBefore=4,
            spaceAfter=10,
        ),
        "h2": ParagraphStyle(
            "h2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=17,
            textColor=ACCENT,
            spaceBefore=14,
            spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10.5,
            leading=16,
            textColor=INK,
            alignment=TA_JUSTIFY,
            spaceAfter=8,
        ),
        "bullet": ParagraphStyle(
            "bullet",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10.5,
            leading=15,
            textColor=INK,
            leftIndent=4,
        ),
        "callout": ParagraphStyle(
            "callout",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10.5,
            leading=15,
            textColor=INK,
            alignment=TA_LEFT,
        ),
        "footer": ParagraphStyle(
            "footer",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8,
            textColor=MUTED,
            alignment=TA_CENTER,
        ),
        "toc": ParagraphStyle(
            "toc",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=11,
            leading=20,
            textColor=INK,
        ),
        "small": ParagraphStyle(
            "small",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=MUTED,
            alignment=TA_CENTER,
        ),
    }


def rule():
    return HRFlowable(width="100%", thickness=1, color=LINE, spaceBefore=4, spaceAfter=12)


def bullets(items, s):
    return ListFlowable(
        [ListItem(Paragraph(item, s["bullet"]), leftIndent=12, bulletColor=ACCENT) for item in items],
        bulletType="bullet",
        start="•",
        leftIndent=16,
        spaceBefore=2,
        spaceAfter=10,
    )


def callout_box(text, s):
    inner = Paragraph(text, s["callout"])
    table = Table([[inner]], colWidths=[16.5 * cm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), SOFT),
                ("BOX", (0, 0), (-1, -1), 0.5, ACCENT),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    return KeepTogether([Spacer(1, 4), table, Spacer(1, 10)])


def feature_grid(pairs, s):
    cells = []
    row = []
    for title, body in pairs:
        cell = Paragraph(f"<b>{title}</b><br/>{body}", s["callout"])
        row.append(cell)
        if len(row) == 2:
            cells.append(row)
            row = []
    if row:
        row.append(Paragraph("", s["callout"]))
        cells.append(row)
    table = Table(cells, colWidths=[8.2 * cm, 8.2 * cm], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), CARD),
                ("BOX", (0, 0), (-1, -1), 0.4, LINE),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return table


def add_page_number(canvas, doc):
    canvas.saveState()
    page = canvas.getPageNumber()
    if page > 1:
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 8)
        canvas.drawCentredString(A4[0] / 2, 12 * mm, f"MindScribe AI — Project Guide  ·  {page}")
    canvas.restoreState()


def build():
    s = styles()
    doc = SimpleDocTemplate(
        str(OUT),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title="MindScribe AI — Project Guide",
        author="MindScribe",
        subject="Plain-language explanation of the MindScribe project",
    )
    story = []

    # Cover
    story.append(Spacer(1, 3.2 * cm))
    story.append(Paragraph("MINDSCRIBE AI", s["cover_brand"]))
    story.append(Paragraph("Project Guide", s["cover_title"]))
    story.append(
        Paragraph(
            "A simple explanation of what this app is, what it does,<br/>and how the whole project fits together.",
            s["cover_sub"],
        )
    )
    story.append(Spacer(1, 0.6 * cm))
    story.append(rule())
    story.append(
        Paragraph(
            "Written for people, not machines.<br/>No heavy jargon. If a tech word appears, it is explained in plain English.",
            s["small"],
        )
    )
    story.append(Spacer(1, 2.2 * cm))
    story.append(
        callout_box(
            "<b>One-sentence summary:</b> MindScribe turns a lecture or meeting recording into a transcript, "
            "chapters, summaries, study notes, and answers — based on what was actually said.",
            s,
        )
    )
    story.append(PageBreak())

    # Contents
    story.append(Paragraph("Contents", s["h1"]))
    story.append(rule())
    for line in [
        "1. What is MindScribe?",
        "2. Who is it for?",
        "3. What can you do with it?",
        "4. How you use it (step by step)",
        "5. What happens behind the scenes",
        "6. The main parts of the project",
        "7. Honesty, privacy, and limits",
        "8. How the software is built",
        "9. Running and deploying it",
        "10. Simple glossary",
    ]:
        story.append(Paragraph(line, s["toc"]))
    story.append(PageBreak())

    # 1
    story.append(Paragraph("1. What is MindScribe?", s["h1"]))
    story.append(rule())
    story.append(
        Paragraph(
            "MindScribe is a web app that helps you understand recordings. You upload an audio or video file "
            "from a lecture, meeting, interview, or seminar. The app listens, writes down what was said, "
            "and then organises that text into useful pieces — like chapters, a short summary, study notes, "
            "flashcards, quiz questions, and action items.",
            s["body"],
        )
    )
    story.append(
        Paragraph(
            "Think of it as a private desk for recordings you still need to make sense of. Instead of scrubbing "
            "through a long video again and again, you can read, search, and ask questions about what was said.",
            s["body"],
        )
    )
    story.append(
        callout_box(
            "<b>Important idea:</b> MindScribe tries to stay faithful to the recording. Summaries and notes "
            "come from the spoken words. If something was never said, the app should not invent it.",
            s,
        )
    )

    # 2
    story.append(Paragraph("2. Who is it for?", s["h1"]))
    story.append(rule())
    story.append(
        Paragraph(
            "Anyone who records spoken content and later needs clear notes from it. Typical users include:",
            s["body"],
        )
    )
    story.append(
        bullets(
            [
                "<b>Students</b> — lecture recordings, revision notes, flashcards, and quiz practice",
                "<b>Professionals</b> — meeting recordings, decisions, and follow-up actions",
                "<b>Researchers / interviewers</b> — searchable transcripts with timestamps",
                "<b>Teams</b> — a shared understanding of what was discussed, without replaying the whole file",
            ],
            s,
        )
    )

    # 3
    story.append(Paragraph("3. What can you do with it?", s["h1"]))
    story.append(rule())
    story.append(
        Paragraph(
            "Here are the main features, in everyday language:",
            s["body"],
        )
    )
    story.append(
        feature_grid(
            [
                ("Your own account", "Sign up, sign in, and keep a private library of recordings."),
                ("Upload & store", "Add an audio or video file, give it a name, and keep it with your account."),
                ("Playback", "Listen or watch the recording again inside the app."),
                ("Transcript", "Read what was said, with speaker labels you can rename."),
                ("Chapters", "See the recording broken into titled sections with start and end times."),
                ("Summaries", "Get short and longer write-ups made from real sentences in the talk."),
                ("Study notes", "Turn lecture content into notes that are easier to revise."),
                ("Flashcards & quiz", "Practice with cards and questions grounded in the transcript."),
                ("Action items", "Pull out tasks only when the recording clearly states them."),
                ("Search", "Find words or ideas across your recordings."),
                ("Ask AI", "Ask a question and get answers tied to spoken lines and timestamps."),
                ("Export", "Download results as TXT, PDF, or CSV when you need them elsewhere."),
            ],
            s,
        )
    )
    story.append(Spacer(1, 8))
    story.append(
        Paragraph(
            "There is also a dashboard and simple analytics so you can see what you have processed and how your library looks over time.",
            s["body"],
        )
    )
    story.append(PageBreak())

    # 4
    story.append(Paragraph("4. How you use it (step by step)", s["h1"]))
    story.append(rule())
    story.append(Paragraph("A typical journey looks like this:", s["body"]))
    story.append(
        bullets(
            [
                "<b>Create an account</b> and sign in.",
                "<b>Upload</b> an audio or video file (or a direct file link). Hosted players like YouTube are not supported — the app needs a real file.",
                "<b>Name the recording</b> and keep it in your library. Length, type, and consent details are recorded with it.",
                "<b>Press Process.</b> You can leave the page. Work continues in the background, and you can come back later.",
                "<b>Open the workspace</b> when processing is done: Overview, Transcript, Chapters, Summary, Notes, Actions, and more.",
                "<b>Rename speakers</b> if the labels are generic (Speaker 1, Speaker 2, and so on).",
                "<b>Search or Ask AI</b> when you want a specific fact, quote, or explanation from that recording.",
                "<b>Export</b> anything you want to keep outside the app.",
            ],
            s,
        )
    )
    story.append(
        callout_box(
            "<b>Tip:</b> Longer recordings take longer to process, especially on a small server. A short clip may finish in about a minute; "
            "a long lecture can take several minutes.",
            s,
        )
    )

    # 5
    story.append(Paragraph("5. What happens behind the scenes", s["h1"]))
    story.append(rule())
    story.append(
        Paragraph(
            "You do not need to know the technical details to use MindScribe. Still, it helps to know the big picture:",
            s["body"],
        )
    )
    story.append(Paragraph("Speech to text", s["h2"]))
    story.append(
        Paragraph(
            "The app uses a speech model called Whisper (via faster-whisper) to turn sound into written words. "
            "On smaller servers it works in short pieces so memory stays under control. Repeated lines are cleaned up.",
            s["body"],
        )
    )
    story.append(Paragraph("Speakers", s["h2"]))
    story.append(
        Paragraph(
            "The system tries to separate different voices and label them. You can rename those labels later so the transcript reads more naturally.",
            s["body"],
        )
    )
    story.append(Paragraph("Structure and notes", s["h2"]))
    story.append(
        Paragraph(
            "Once the transcript exists, the app builds chapters, summaries, study materials, and action items from that text. "
            "When a Cursor API key is configured, Cursor Cloud Agents help write clearer chapters, notes, flashcards, quizzes, and Ask AI answers — "
            "still based on the transcript, not on guessing from outside knowledge.",
            s["body"],
        )
    )
    story.append(Paragraph("Local helpers", s["h2"]))
    story.append(
        Paragraph(
            "Small models trained in this project help with things like topic cues, discourse patterns, and which sentences look important. "
            "Search can match exact words or similar meaning. Ask AI is designed to quote what was said, or clearly say when the answer is not in the recording.",
            s["body"],
        )
    )
    story.append(PageBreak())

    # 6
    story.append(Paragraph("6. The main parts of the project", s["h1"]))
    story.append(rule())
    story.append(
        Paragraph(
            "The project folder is organised into a few clear pieces:",
            s["body"],
        )
    )
    story.append(
        bullets(
            [
                "<b>frontend/</b> — The website you see in the browser (screens for login, library, upload, workspace, search, assistant, settings).",
                "<b>backend/</b> — The server that stores accounts, files, and results, and runs processing jobs.",
                "<b>ml/</b> — Training scripts and saved models for the small text classifiers used inside the pipeline.",
                "<b>storage/</b> — Local place for uploaded files when you run the app on your own computer.",
                "<b>Dockerfile / railway.json</b> — Packaging so the whole app can run as one service on a host like Railway.",
            ],
            s,
        )
    )
    story.append(Paragraph("What you see in the website", s["h2"]))
    story.append(
        Paragraph(
            "There is a public landing page, then account pages (sign in, register, password reset). After login you get a dashboard, "
            "a recordings list, an upload page, a detailed recording workspace, search, an Ask AI assistant page, analytics, profile, and settings.",
            s["body"],
        )
    )
    story.append(Paragraph("What the server does", s["h2"]))
    story.append(
        Paragraph(
            "The backend handles security (passwords and tokens), uploads, background processing, transcripts, chapters, notes, search, Ask AI, exports, and usage analytics. "
            "It talks to a PostgreSQL database. Redis may be present in local setups, but the main product path does not depend on a separate queue worker process — "
            "the API can run processing in the background itself.",
            s["body"],
        )
    )

    # 7
    story.append(Paragraph("7. Honesty, privacy, and limits", s["h1"]))
    story.append(rule())
    story.append(
        bullets(
            [
                "<b>Private library:</b> Recordings belong to your account.",
                "<b>Consent awareness:</b> The app records that you are uploading content you are allowed to process.",
                "<b>No invented facts (by design):</b> Summaries prefer real transcript sentences. Ask AI should cite spoken lines or admit the answer is missing.",
                "<b>Speech quality varies:</b> Accents, noise, overlapping talk, and some languages can make the transcript imperfect. Bad audio means weaker notes.",
                "<b>Action items are careful:</b> Tasks, assignees, and deadlines appear only when the recording actually states them.",
                "<b>Small-server limits:</b> On a trial host with limited memory, the speech model runs in a lighter mode so the app stays stable.",
            ],
            s,
        )
    )
    story.append(
        callout_box(
            "<b>What Cursor does and does not do:</b> Cursor can help write notes and answers from text. "
            "It does not replace Whisper for listening to audio. Speech recognition still happens in the MindScribe server.",
            s,
        )
    )

    # 8
    story.append(Paragraph("8. How the software is built", s["h1"]))
    story.append(rule())
    story.append(
        Paragraph(
            "If you are curious about the stack, here is the short version:",
            s["body"],
        )
    )
    story.append(
        bullets(
            [
                "<b>Frontend:</b> React + Vite + Material UI — modern web pages with a clean workspace feel.",
                "<b>Backend:</b> FastAPI (Python) — a fast API that serves both the JSON endpoints and, in production, the built website.",
                "<b>Database:</b> PostgreSQL — stores users, recordings, transcripts, chapters, notes, and jobs.",
                "<b>Speech:</b> faster-whisper (Whisper model) + FFmpeg for audio handling.",
                "<b>Intelligence:</b> local TF-IDF classifiers + optional Cursor Cloud Agents for richer writing from the transcript.",
                "<b>Tests:</b> backend pytest suite, including pipeline checks that can run without downloading Whisper every time.",
            ],
            s,
        )
    )
    story.append(PageBreak())

    # 9
    story.append(Paragraph("9. Running and deploying it", s["h1"]))
    story.append(rule())
    story.append(Paragraph("On your own computer", s["h2"]))
    story.append(
        Paragraph(
            "You typically start PostgreSQL (and optionally Redis) with Docker Compose, install Python packages for the backend, "
            "run database migrations, train or load the small classifiers, start the API, then install and run the frontend. "
            "The website opens at a local address (commonly http://localhost:5173), and the API docs are available from the backend port.",
            s["body"],
        )
    )
    story.append(Paragraph("On Railway (cloud)", s["h2"]))
    story.append(
        Paragraph(
            "The project can be packaged as one Docker image that builds the website and serves it together with the API. "
            "Secrets such as the database URL and Cursor API key are set as server variables — they are not baked into the image. "
            "A public URL is generated for the service. Uploaded files should live on a mounted volume if you want them to survive restarts.",
            s["body"],
        )
    )
    story.append(
        Paragraph(
            "Live deployment for this project (when active): <b>https://mindscribe-production-87a067b8.up.railway.app</b>",
            s["body"],
        )
    )

    # 10
    story.append(Paragraph("10. Simple glossary", s["h1"]))
    story.append(rule())
    glossary = [
        ("<b>Transcript</b>", "The written version of what people said in the recording."),
        ("<b>Segment</b>", "One short piece of the transcript, usually with a start time and end time."),
        ("<b>Chapter</b>", "A titled section of the recording, like a table of contents with timestamps."),
        ("<b>Summary</b>", "A shorter version of the content, built from what was said."),
        ("<b>Action item</b>", "A task mentioned in the meeting or lecture that someone should do."),
        ("<b>Ask AI</b>", "A chat-style question box that answers using the transcript."),
        ("<b>API</b>", "The server interface the website talks to when it saves or loads data."),
        ("<b>Pipeline</b>", "The automatic sequence: speech → transcript → chapters/notes/search index."),
        ("<b>Whisper</b>", "The speech recognition model that turns audio into text."),
        ("<b>Deploy</b>", "Putting the finished app on a public server so others can open it in a browser."),
    ]
    for term, meaning in glossary:
        story.append(Paragraph(f"{term} — {meaning}", s["body"]))

    story.append(Spacer(1, 16))
    story.append(rule())
    story.append(
        Paragraph(
            "End of guide · MindScribe AI · Built to turn spoken recordings into clear, usable notes.",
            s["small"],
        )
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    print(OUT)
    print(OUT.stat().st_size)


if __name__ == "__main__":
    build()
