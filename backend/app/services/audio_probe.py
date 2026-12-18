import json
import logging
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)


def probe_duration_seconds(path: Path) -> float | None:
    try:
        completed = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "json",
                str(path),
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        logger.warning("ffprobe could not read %s: %s", path.name, exc)
        return None
    if completed.returncode != 0:
        logger.warning("ffprobe failed for %s: %s", path.name, completed.stderr.strip())
        return None
    try:
        payload = json.loads(completed.stdout or "{}")
        duration = float(payload["format"]["duration"])
    except (KeyError, TypeError, ValueError, json.JSONDecodeError):
        return None
    if duration < 0:
        return None
    return duration
