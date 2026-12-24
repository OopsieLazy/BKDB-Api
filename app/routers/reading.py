"""Reading tracker endpoint: PATCH /api/books/{book_id}/reading.

Updates the default profile's reading entry (status, rating, review, notes,
dates, progress, owned copies, read count, custom shelves) and returns the
updated BookRead so the frontend cache stays in sync.
"""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.routers.books import BookFromPath
from app.routers.profiles import ProfileId
from app.schemas import BookRead, ReadingUpdate

router = APIRouter(prefix="/books/{book_id}/reading", tags=["reading"])

DbSession = Annotated[Session, Depends(get_db)]


@router.patch("", response_model=BookRead)
def update_reading(
    payload: ReadingUpdate, book: BookFromPath, db: DbSession, profile_id: ProfileId
):
    """Apply only the reading fields included in the JSON body."""
    updated = crud.update_reading(db, book, payload, profile_id)
    return BookRead.from_book(updated, profile_id)
