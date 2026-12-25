"""Cover image upload, removal, and local serving (M5.3).

Uploaded images are validated by size and magic bytes, stored locally with
generated filenames, and served from /api/covers/<filename>. Existing provider
cover URLs remain supported; only locally stored files are deleted.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app import crud
from app.covers import (
    MAX_COVER_BYTES,
    MEDIA_TYPES,
    delete_local_cover,
    resolve_cover_path,
    save_cover_file,
)
from app.database import get_db
from app.routers.books import BookFromPath
from app.routers.profiles import ProfileId
from app.schemas import BookRead

router = APIRouter(tags=["covers"])
DbSession = Annotated[Session, Depends(get_db)]


@router.post("/books/{book_id}/cover", response_model=BookRead)
def upload_book_cover(
    book: BookFromPath,
    profile_id: ProfileId,
    db: DbSession,
    file: UploadFile = File(...),
):
    """Upload a PNG/JPEG/WebP cover (max 2 MB), replacing any old local file."""
    raw = file.file.read(MAX_COVER_BYTES + 1)
    if len(raw) > MAX_COVER_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Cover image must be 2 MB or smaller.",
        )
    if not raw:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Choose a cover image to upload.",
        )
    try:
        new_url = save_cover_file(book.id, raw)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
    old_url = book.cover_url
    updated = crud.update_book_cover(db, book, new_url)
    if old_url != new_url:
        delete_local_cover(old_url)
    return BookRead.from_book(updated, profile_id)


@router.delete("/books/{book_id}/cover", response_model=BookRead)
def remove_book_cover(book: BookFromPath, profile_id: ProfileId, db: DbSession):
    """Clear the cover URL and delete the local file when it is a local cover."""
    old_url = book.cover_url
    updated = crud.update_book_cover(db, book, None)
    delete_local_cover(old_url)
    return BookRead.from_book(updated, profile_id)


@router.get("/covers/{filename}")
def read_cover(filename: str):
    """Serve a stored local cover image (generated filenames only)."""
    path = resolve_cover_path(filename)
    if path is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cover not found",
        )
    media_type = MEDIA_TYPES.get(path.suffix.lower(), "application/octet-stream")
    return FileResponse(
        path,
        media_type=media_type,
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )
