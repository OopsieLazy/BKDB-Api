"""The /api/books endpoints: GET, POST, PATCH, and DELETE.

REST pattern: the URL names the thing, the HTTP method says what to do:
  GET    /api/books        list / search books
  POST   /api/books        create a book           -> 201 Created
  GET    /api/books/{id}   get one book            -> 404 if missing
  PATCH  /api/books/{id}   change some fields      -> 404 if missing
  DELETE /api/books/{id}   delete a book           -> 204 No Content

Routers handle HTTP only; the database work lives in crud.py.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.models import Book
from app.routers.profiles import ProfileId
from app.schemas import READING_STATUSES, BookCreate, BookRead, BookUpdate

router = APIRouter(prefix="/books", tags=["books"])

# "This parameter is a Session, fetched by calling get_db()." Naming it once
# saves repeating Annotated[Session, Depends(get_db)] in every endpoint.
DbSession = Annotated[Session, Depends(get_db)]


def get_book_or_404(book_id: int, db: DbSession) -> Book:
    """Reusable dependency: load {book_id} or stop with a 404.

    GET, PATCH, and DELETE all need this, so the "not found" check is written
    only once.
    """
    book = crud.get_book(db, book_id)
    if book is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found")
    return book


# Any endpoint with a `book: BookFromPath` parameter receives the loaded book.
BookFromPath = Annotated[Book, Depends(get_book_or_404)]


def _require_division(db: Session, division_id: int) -> None:
    """Pydantic checks the 0..990 range; only the DB knows what exists."""
    if crud.get_division(db, division_id) is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Dewey division {division_id} does not exist",
        )


def _require_dewey_number(division_id: int, dewey_number: str | None) -> None:
    """A strict DDC number must sit inside the chosen Dewey division.

    DDC divisions cover ten numbers (e.g. 810 covers 810-819), so 813.6
    belongs to division 810: floor(813 / 10) * 10 == 810.
    """
    if not dewey_number:
        return
    number_division = (int(dewey_number[:3]) // 10) * 10
    if number_division != division_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(f"Dewey number {dewey_number} must belong to division {division_id:03d}"),
        )


@router.get("", response_model=list[BookRead])
def list_books(
    db: DbSession,
    profile_id: ProfileId,
    search: Annotated[
        str | None,
        Query(description="Matches title or author, partial, any case"),
    ] = None,
    author_id: int | None = None,
    division_id: int | None = None,
    collection: Annotated[
        str | None,
        Query(description="Local shelving collection, e.g. Fiction or YA Fiction"),
    ] = None,
    reading_status: Annotated[
        str | None,
        Query(description="Reading status: want_to_read, reading, read, on_hold, or dropped"),
    ] = None,
    tag: Annotated[
        str | None,
        Query(description="Shared library tag name (case-insensitive)"),
    ] = None,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
):
    """Search/filter the library; returns a list sorted by title then id."""
    if reading_status not in (None, *READING_STATUSES):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=("reading_status must be one of: " + ", ".join(READING_STATUSES)),
        )
    books = crud.list_books(
        db,
        search=search,
        author_id=author_id,
        division_id=division_id,
        collection=collection,
        reading_status=reading_status,
        tag=tag,
        profile_id=profile_id,
        skip=skip,
        limit=limit,
    )
    return [BookRead.from_book(book, profile_id) for book in books]


@router.post("", response_model=BookRead, status_code=status.HTTP_201_CREATED)
def create_book(payload: BookCreate, db: DbSession, profile_id: ProfileId):
    """Create a book. `payload` has already passed every BookCreate rule."""
    _require_division(db, payload.division_id)
    _require_dewey_number(payload.division_id, payload.dewey_number)
    return BookRead.from_book(crud.create_book(db, payload), profile_id)


@router.get("/{book_id}", response_model=BookRead)
def read_book(book: BookFromPath, profile_id: ProfileId):
    """Return one book (the dependency already loaded it or raised 404)."""
    return BookRead.from_book(book, profile_id)


@router.patch("/{book_id}", response_model=BookRead)
def update_book(payload: BookUpdate, book: BookFromPath, db: DbSession, profile_id: ProfileId):
    """Change only the fields included in the JSON body."""
    # Only validate the division if the request actually changes it.
    if payload.division_id is not None:
        _require_division(db, payload.division_id)
    effective_division = (
        payload.division_id if payload.division_id is not None else book.division_id
    )
    if "dewey_number" in payload.model_fields_set:
        _require_dewey_number(effective_division, payload.dewey_number)
    elif payload.division_id is not None and book.dewey_number:
        # Moving a book to another division must not leave a mismatched DDC number.
        _require_dewey_number(effective_division, book.dewey_number)
    return BookRead.from_book(crud.update_book(db, book, payload), profile_id)


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(book: BookFromPath, db: DbSession) -> None:
    """Delete exactly one book by id; returns 204 with no body."""
    crud.delete_book(db, book)
