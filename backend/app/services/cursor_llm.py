from __future__ import annotations

import base64
import json
import logging
import time
import urllib.error
import urllib.request

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_API = "https://api.cursor.com"
_FINISHED = {"FINISHED", "ERROR", "CANCELLED", "EXPIRED"}
_POLL_SECONDS = 3
_FAILURES = (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError)


def _call(auth: str, method: str, path: str, body: dict | None = None) -> dict:
    request = urllib.request.Request(
        f"{_API}{path}",
        method=method,
        data=json.dumps(body).encode("utf-8") if body is not None else None,
        headers={"Authorization": auth, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        loaded = json.loads(response.read().decode("utf-8") or "{}")
    return loaded if isinstance(loaded, dict) else {}


def _run_agent(prompt: str, key: str, model: str, wait_seconds: int) -> str | None:
    """Start one Cursor cloud agent with no repository, wait for its reply, then delete it."""
    auth = "Basic " + base64.b64encode(f"{key}:".encode("utf-8")).decode("ascii")
    created = _call(
        auth,
        "POST",
        "/v1/agents",
        {"prompt": {"text": prompt}, "model": {"id": model}, "name": "MindScribe"},
    )
    agent_id = (created.get("agent") or {}).get("id")
    run_id = (created.get("run") or {}).get("id")
    if not agent_id or not run_id:
        return None
    try:
        deadline = time.monotonic() + wait_seconds
        while time.monotonic() < deadline:
            time.sleep(_POLL_SECONDS)
            run = _call(auth, "GET", f"/v1/agents/{agent_id}/runs/{run_id}")
            status = run.get("status")
            if status == "FINISHED":
                text = run.get("result")
                return text if isinstance(text, str) else None
            if status in _FINISHED:
                return None
        return None
    finally:
        # The agent holds the transcript text, so it is removed once the reply is read.
        try:
            _call(auth, "DELETE", f"/v1/agents/{agent_id}")
        except _FAILURES:
            logger.warning("Could not delete the Cursor agent after reading its reply.")


def ask_cursor(prompt: str, wait_seconds: int = 180) -> str | None:
    """Send one prompt to Cursor, signed in with CURSOR_API_KEY, and return the reply text.

    Returns None when Cursor is turned off, the key is missing, or the call
    fails, so every caller can keep its own on-device method as the fallback.
    """
    settings = get_settings()
    key = settings.cursor_api_key.strip()
    if not settings.cursor_enabled or not key:
        return None
    try:
        text = _run_agent(prompt, key, settings.cursor_model, wait_seconds)
    except _FAILURES as error:
        logger.warning("Cursor request failed: %s", str(error).replace(key, "[key]")[:300])
        return None
    if not text or not text.strip():
        return None
    return text.strip()


def explain_from_lines(question: str, lines: list[str]) -> str | None:
    """Answer a question from the transcript lines. None means Cursor gave no answer."""
    if not lines:
        return None
    transcript = "\n".join(f"- {line}" for line in lines)
    prompt = (
        "You answer one question about a recording. Use only the transcript below. "
        "This works for any subject. If the speaker lists items, count the items in that list. "
        "Do not add facts from outside the transcript. "
        "Do not use tools, run commands, or create files. Reply with text only. "
        "Write two or three plain sentences and no markdown. "
        "If the transcript does not contain the answer, reply with exactly: "
        "The recording does not contain enough information to answer that.\n\n"
        f"Question: {question}\n\nTranscript lines:\n{transcript}"
    )
    text = ask_cursor(prompt)
    if text is None:
        return None
    cleaned = " ".join(text.split())
    return cleaned or None
