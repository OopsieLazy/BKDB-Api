"""Local cover image storage helpers (M5.3).

Uploaded covers are small validated image files stored under settings.covers_dir
with generated filenames and served from /api/covers/<filename>. Stored
book.cover_url uses that relative path; external provider URLs stay untouched.
"""

from __future__ import annotations

import re
from pathlib import Path
from uuid import uuid4

from app.config import settings

MAX_COVER_BYTES = 2 * 1024 * 1024
LOCAL_COVER_RE = re.compile(r"^/api/covers/([A-Za-z0-9_-]+\.(?:jpg|jpeg|png|webp))$")
FILENAME_RE = re.compile(r"^[A-Za-z0-9_-]+\.(?:jpg|jpeg|png|webp)$")
MEDIA_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}


def detect_image_extension(data: bytes) -> str | None:
    """Identify JPEG/PNG/WebP by magic bytes; extension is chosen by content."""
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def save_cover_file(book_id: int, data: bytes) -> str:
    """Write a validated cover file and return its /api/covers/... URL."""
    extension = detect_image_extension(data)
    if extension is None:
        raise ValueError("Cover must be a PNG, JPEG, or WebP image.")
    directory = settings.covers_dir
    try:
        directory.mkdir(parents=True, exist_ok=True)
        filename = f"book-{book_id}-{uuid4().hex}.{extension}"
        (directory / filename).write_bytes(data)
    except OSError as exc:
        raise RuntimeError("Could not save the cover image on this server.") from exc
    return f"/api/covers/{filename}"


def resolve_cover_path(filename: str) -> Path | None:
    """Resolve a safe generated cover filename inside settings.covers_dir."""
    if not FILENAME_RE.fullmatch(filename):
        return None
    directory = settings.covers_dir
    try:
        directory_resolved = directory.resolve()
        candidate = (directory / filename).resolve()
    except OSError:
        return None
    if candidate.parent != directory_resolved or not candidate.is_file():
        return None
    return candidate


def delete_local_cover(cover_url: str | None) -> None:
    """Best-effort delete of a locally stored cover (never remote provider URLs)."""
    match = LOCAL_COVER_RE.fullmatch(cover_url or "")
    if not match:
        return
    path = resolve_cover_path(match.group(1))
    if path is not None:
        try:
            path.unlink()
        except OSError:
            # Stale file cleanup is best effort; the DB row already changed.
            pass
