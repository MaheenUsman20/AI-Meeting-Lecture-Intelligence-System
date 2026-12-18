import logging
import shutil
from pathlib import Path

import httpx

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.services.media_files import (
    ALLOWED_EXTENSIONS,
    MIME_EXTENSION,
    assert_public_http_url,
    extension_of,
    matches_media_signature,
)

logger = logging.getLogger(__name__)


def absolute_storage_path(storage_key: str) -> Path:
    settings = get_settings()
    root = settings.upload_path.resolve()
    path = (root / storage_key).resolve()
    if root != path and root not in path.parents:
        raise AppError(500, "Stored file path is invalid.")
    return path


def delete_storage_key(storage_key: str) -> None:
    path = absolute_storage_path(storage_key)
    directory = path.parent
    root = get_settings().upload_path.resolve()
    if directory != root and root in directory.parents and directory.exists():
        shutil.rmtree(directory)


def read_header(path: Path, size: int = 16) -> bytes:
    with path.open("rb") as handle:
        return handle.read(size)


def validate_saved_media(path: Path, extension: str) -> None:
    if extension not in ALLOWED_EXTENSIONS:
        raise AppError(400, "Upload an mp3, wav, m4a, mp4, mov, or webm file.")
    header = read_header(path)
    if not matches_media_signature(header, extension):
        raise AppError(400, "The file contents do not match the declared audio or video type.")


def save_upload_file(upload_file, destination: Path, max_bytes: int) -> int:
    destination.parent.mkdir(parents=True, exist_ok=True)
    size = 0
    source = upload_file.file
    source.seek(0)
    with destination.open("wb") as handle:
        while True:
            chunk = source.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > max_bytes:
                handle.close()
                destination.unlink(missing_ok=True)
                raise AppError(413, f"File exceeds the {max_bytes // (1024 * 1024)} MB limit.")
            handle.write(chunk)
    if size == 0:
        destination.unlink(missing_ok=True)
        raise AppError(400, "The uploaded file is empty.")
    return size


def download_direct_media(url: str, destination: Path, max_bytes: int) -> tuple[int, str, str]:
    """Download a direct media file. Rejects hosted pages, private hosts, and oversized responses."""
    assert_public_http_url(url)
    destination.parent.mkdir(parents=True, exist_ok=True)
    current = url
    try:
        with httpx.Client(timeout=httpx.Timeout(20.0, read=120.0), follow_redirects=False) as client:
            for _ in range(3):
                assert_public_http_url(current)
                with client.stream("GET", current) as response:
                    if response.status_code in {301, 302, 303, 307, 308}:
                        location = response.headers.get("location")
                        if not location:
                            raise AppError(400, "The link redirected without a destination.")
                        current = str(httpx.URL(current).join(location))
                        continue
                    if response.status_code >= 400:
                        raise AppError(400, "The file link could not be downloaded.")
                    content_type = response.headers.get("content-type", "").split(";")[0].strip().lower()
                    extension = _extension_for_download(current, content_type)
                    if content_type and content_type not in MIME_EXTENSION and content_type != "application/octet-stream":
                        raise AppError(
                            400,
                            "This link is not a direct audio or video file. Hosted pages and players are not supported.",
                        )
                    declared = response.headers.get("content-length")
                    if declared and declared.isdigit() and int(declared) > max_bytes:
                        raise AppError(413, f"File exceeds the {max_bytes // (1024 * 1024)} MB limit.")
                    size = 0
                    with destination.open("wb") as handle:
                        for chunk in response.iter_bytes(1024 * 1024):
                            size += len(chunk)
                            if size > max_bytes:
                                handle.close()
                                destination.unlink(missing_ok=True)
                                raise AppError(413, f"File exceeds the {max_bytes // (1024 * 1024)} MB limit.")
                            handle.write(chunk)
                    if size == 0:
                        destination.unlink(missing_ok=True)
                        raise AppError(400, "The link returned an empty file.")
                    filename = _filename_from_url(current, extension)
                    return size, extension, filename
    except AppError:
        destination.unlink(missing_ok=True)
        raise
    except httpx.HTTPError as exc:
        destination.unlink(missing_ok=True)
        logger.info("Direct media download failed: %s", exc.__class__.__name__)
        raise AppError(400, "The file link could not be downloaded.") from exc
    raise AppError(400, "The link redirected too many times.")


def _extension_for_download(url: str, content_type: str) -> str:
    path_ext = extension_of(urlparse_path(url))
    if path_ext in ALLOWED_EXTENSIONS:
        return path_ext
    mapped = MIME_EXTENSION.get(content_type)
    if mapped:
        return mapped
    raise AppError(
        400,
        "Only direct mp3, wav, m4a, mp4, mov, and webm links are accepted.",
    )


def urlparse_path(url: str) -> str:
    from urllib.parse import urlparse

    return urlparse(url).path


def _filename_from_url(url: str, extension: str) -> str:
    name = Path(urlparse_path(url)).name or f"recording{extension}"
    if extension_of(name) not in ALLOWED_EXTENSIONS:
        name = f"{Path(name).stem or 'recording'}{extension}"
    return name[:255]
