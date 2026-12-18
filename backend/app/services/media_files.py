import ipaddress
import socket
from urllib.parse import urlparse

from app.core.exceptions import AppError

ALLOWED_EXTENSIONS = {".mp3", ".wav", ".m4a", ".mp4", ".mov", ".webm"}

EXTENSION_MIME = {
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".m4a": "audio/mp4",
    ".mp4": "video/mp4",
    ".mov": "video/quicktime",
    ".webm": "video/webm",
}

MIME_EXTENSION = {
    "audio/mpeg": ".mp3",
    "audio/mp3": ".mp3",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
    "audio/wave": ".wav",
    "audio/mp4": ".m4a",
    "audio/x-m4a": ".m4a",
    "audio/m4a": ".m4a",
    "video/mp4": ".mp4",
    "video/quicktime": ".mov",
    "video/webm": ".webm",
    "audio/webm": ".webm",
}

# Hosted pages are not direct media files. MindScribe does not download them.
BLOCKED_HOST_SUFFIXES = (
    "youtube.com",
    "youtu.be",
    "vimeo.com",
    "drive.google.com",
    "docs.google.com",
    "dropbox.com",
    "facebook.com",
    "fb.watch",
    "instagram.com",
    "tiktok.com",
    "twitter.com",
    "x.com",
    "loom.com",
    "zoom.us",
    "meet.google.com",
)


def extension_of(filename: str) -> str:
    dot = filename.rfind(".")
    if dot < 0:
        return ""
    return filename[dot:].lower()


def matches_media_signature(header: bytes, extension: str) -> bool:
    if extension in {".mp4", ".m4a", ".mov"}:
        return len(header) >= 12 and header[4:8] == b"ftyp"
    if extension == ".wav":
        return len(header) >= 12 and header.startswith(b"RIFF") and header[8:12] == b"WAVE"
    if extension == ".webm":
        return header.startswith(b"\x1a\x45\xdf\xa3")
    if extension == ".mp3":
        if header.startswith(b"ID3"):
            return True
        return len(header) >= 2 and header[0] == 0xFF and (header[1] & 0xE0) == 0xE0
    return False


def host_is_blocked(host: str) -> bool:
    normalized = host.lower().strip(".")
    return any(normalized == suffix or normalized.endswith(f".{suffix}") for suffix in BLOCKED_HOST_SUFFIXES)


def _address_is_public(ip_text: str) -> bool:
    ip = ipaddress.ip_address(ip_text)
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    )


def assert_public_http_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise AppError(400, "Enter a direct http or https link to an audio or video file.")
    host = parsed.hostname
    if host_is_blocked(host):
        raise AppError(
            400,
            "This link is from a hosted video site. Paste a direct file URL ending in mp3, wav, m4a, mp4, mov, or webm.",
        )
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
    except socket.gaierror as exc:
        raise AppError(400, "That link's host could not be resolved.") from exc
    addresses = {info[4][0] for info in infos}
    if not addresses or not all(_address_is_public(address) for address in addresses):
        raise AppError(400, "Links to local or private network addresses are not allowed.")
    return host
