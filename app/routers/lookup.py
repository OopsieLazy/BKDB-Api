"""Reverse lookup endpoint: title + author -> matching editions/ISBNs/covers."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.isbn_lookup import IsbnProviderError
from app.schemas import BookLookupCandidate
from app.title_lookup import lookup_books_by_title_author

router = APIRouter(prefix="/lookup", tags=["lookup"])


@router.get("", response_model=list[BookLookupCandidate])
def lookup_by_title_author(
    title: Annotated[str, Query(min_length=1, max_length=300)],
    author: Annotated[str | None, Query(max_length=200)] = None,
):
    """Return up to five matching editions with ISBNs and cover URLs.

    This is a convenience prefill search, not a save: the client must pick an
    edition and still POST/PATCH the book explicitly.
    """
    clean_title = title.strip()
    clean_author = author.strip() if author else None
    if not clean_title:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Title is required for a book lookup.",
        )
    try:
        return lookup_books_by_title_author(clean_title, clean_author)
    except IsbnProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The book lookup service is unavailable right now. Try again shortly.",
        ) from exc
