"""GET /api/isbn/{isbn}: metadata lookup with a SQLite cache.

The endpoint validates/normalizes the ISBN, serves a fresh cached result when
present, otherwise calls Open Library then Google Books, caches the result in
`isbn_lookup_cache`, and returns it for the React form to prefill.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.isbn import normalize_isbn
from app.isbn_lookup import IsbnProviderError, lookup_isbn
from app.schemas import IsbnLookup

router = APIRouter(prefix="/isbn", tags=["isbn"])

DbSession = Annotated[Session, Depends(get_db)]


@router.get("/{isbn}", response_model=IsbnLookup)
def lookup_isbn_endpoint(isbn: str, db: DbSession):
    """Validate an ISBN and return provider metadata (cached after first lookup)."""
    try:
        pair = normalize_isbn(isbn)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc

    cached = crud.get_cached_isbn_lookup(db, pair.isbn13)
    if cached is not None:
        return cached

    try:
        result = lookup_isbn(pair.isbn13)
    except IsbnProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The ISBN lookup service is unavailable right now. Try again shortly.",
        ) from exc

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No book found for ISBN {pair.isbn13}.",
        )

    crud.save_cached_isbn_lookup(db, result)
    return result
