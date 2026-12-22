"""The /api/authors endpoints (read-only).

Authors are created automatically when a book is added, so there is no POST
here. Same pattern as books.py, just smaller.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import AuthorRead

router = APIRouter(prefix="/authors", tags=["authors"])

DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=list[AuthorRead])
def list_authors(db: DbSession):
    """All authors, sorted by name."""
    return crud.list_authors(db)


@router.get("/{author_id}", response_model=AuthorRead)
def read_author(author_id: int, db: DbSession):
    """One author by id, or 404."""
    author = crud.get_author(db, author_id)
    if author is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Author not found")
    return author
