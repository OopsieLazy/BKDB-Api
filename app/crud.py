"""Database operations: Create, Read, Update, Delete (no HTTP in here).

Routers decide what a "not found" or validation error means for the web. These
functions take a Session plus plain data and return database objects, so a
script, test, or future import job can reuse them without FastAPI.

SQLAlchemy sends values as bound parameters (like ? placeholders), so queries
here are protected from SQL injection automatically.
"""

import json
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from pydantic import ValidationError
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.isbn import normalize_isbn
from app.models import (
    Author,
    Book,
    BookImage,
    DeweyClass,
    DeweyDivision,
    IsbnLookupCache,
)
from app.schemas import BookCreate, BookUpdate, IsbnLookup

ISBN_CACHE_MAX_AGE = timedelta(days=30)


def _escape_like(value: str) -> str:
    """Escape SQL LIKE wildcards so a search for '100%' matches literally."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


# --- Authors ----------------------------------------------------------------


def get_or_create_author(db: Session, name: str) -> Author:
    """Find an author by name without caring about capitals, or create one.

    Trimming and case-insensitive matching keeps 'steven strogatz' attached to
    the existing 'Steven Strogatz' row instead of making a duplicate.
    """
    clean_name = name.strip()
    author = db.scalar(select(Author).where(func.lower(Author.name) == clean_name.lower()))
    if author is None:
        author = Author(name=clean_name)
        db.add(author)
        # Send the INSERT now so author.id has a value; the caller still
        # decides when the whole transaction commits.
        db.flush()
    return author


def list_authors(db: Session) -> Sequence[Author]:
    return db.scalars(select(Author).order_by(Author.name)).all()


def get_author(db: Session, author_id: int) -> Author | None:
    return db.get(Author, author_id)


# --- Dewey ------------------------------------------------------------------


def get_division(db: Session, division_id: int) -> DeweyDivision | None:
    return db.get(DeweyDivision, division_id)


def list_dewey_classes(db: Session) -> Sequence[DeweyClass]:
    stmt = (
        select(DeweyClass)
        # selectinload fetches every class's divisions in one extra query
        # instead of one query per class (avoids the N+1 trap).
        .options(selectinload(DeweyClass.divisions))
        .order_by(DeweyClass.id)
    )
    return db.scalars(stmt).all()


# --- Books ------------------------------------------------------------------


def _book_query():
    """Starting point for book queries: load author/division in the same call.

    joinedload pulls the related rows in one JOIN. Without it, returning 50
    books would run extra queries for each author and division.
    """
    return select(Book).options(joinedload(Book.author), joinedload(Book.division))


def get_book(db: Session, book_id: int) -> Book | None:
    return db.scalar(_book_query().where(Book.id == book_id))


def list_books(
    db: Session,
    *,
    search: str | None = None,
    author_id: int | None = None,
    division_id: int | None = None,
    collection: str | None = None,
    skip: int = 0,
    limit: int = 50,
) -> Sequence[Book]:
    """List books with optional search/filter and simple pagination."""
    stmt = _book_query()
    if search:
        pattern = f"%{_escape_like(search)}%"
        # Match title, author, ISBN, strict DDC number, collection, or shelf code.
        stmt = stmt.where(
            or_(
                Book.title.ilike(pattern, escape="\\"),
                Book.author.has(Author.name.ilike(pattern, escape="\\")),
                Book.isbn_13.ilike(pattern, escape="\\"),
                Book.isbn_10.ilike(pattern, escape="\\"),
                Book.dewey_number.ilike(pattern, escape="\\"),
                Book.collection.ilike(pattern, escape="\\"),
                Book.call_number.ilike(pattern, escape="\\"),
            )
        )
    if author_id is not None:
        stmt = stmt.where(Book.author_id == author_id)
    if division_id is not None:
        stmt = stmt.where(Book.division_id == division_id)
    if collection and collection.strip():
        stmt = stmt.where(func.lower(Book.collection) == collection.strip().lower())
    stmt = stmt.order_by(Book.title, Book.id).offset(skip).limit(limit)
    return db.scalars(stmt).all()


def create_book(db: Session, data: BookCreate) -> Book:
    """Create a book (and its author if new) in one transaction.

    `data` has already been validated by Pydantic. The router also confirms
    the Dewey division exists; crud still checks so scripts get a clear error.
    """
    division = get_division(db, data.division_id)
    if division is None:
        raise ValueError(f"Dewey division {data.division_id} does not exist")

    author = get_or_create_author(db, data.author_name)
    pair = normalize_isbn(data.isbn) if data.isbn else None
    book = Book(
        title=data.title,
        synopsis=data.synopsis,
        date_published=data.date_published,
        isbn_10=pair.isbn10 if pair else None,
        isbn_13=pair.isbn13 if pair else None,
        publisher=data.publisher,
        page_count=data.page_count,
        cover_url=data.cover_url,
        dewey_number=data.dewey_number,
        collection=data.collection,
        call_number=data.call_number,
        author=author,
        division=division,
    )
    db.add(book)
    # Saves the author (if new) and the book together, or neither.
    db.commit()
    db.refresh(book)
    # Re-read with joinedload so response serialization never needs a lazy
    # query after the request's session closes.
    return get_book(db, book.id) or book


def update_book(db: Session, book: Book, data: BookUpdate) -> Book:
    """Apply only the fields the client actually sent."""
    changes = data.model_dump(exclude_unset=True)
    if "isbn" in changes:
        raw_isbn = changes.pop("isbn")
        if raw_isbn:
            pair = normalize_isbn(raw_isbn)
            book.isbn_10 = pair.isbn10
            book.isbn_13 = pair.isbn13
        else:
            book.isbn_10 = None
            book.isbn_13 = None
    if "author_name" in changes:
        book.author = get_or_create_author(db, changes.pop("author_name"))
    if "division_id" in changes:
        division = get_division(db, changes.pop("division_id"))
        if division is None:
            raise ValueError("Dewey division does not exist")
        book.division = division
    for field, value in changes.items():
        setattr(book, field, value)
    db.commit()
    db.refresh(book)
    return get_book(db, book.id) or book


def delete_book(db: Session, book: Book) -> None:
    """Delete one book; images go with it through the model cascade."""
    db.delete(book)
    db.commit()


def get_book_images(db: Session, book_id: int) -> Sequence[BookImage]:
    """Return image rows for a book (reserved for future uploaded gallery images)."""
    return db.scalars(
        select(BookImage).where(BookImage.book_id == book_id).order_by(BookImage.id)
    ).all()


# --- ISBN lookup cache ------------------------------------------------------


def get_cached_isbn_lookup(db: Session, isbn_13: str) -> IsbnLookup | None:
    """Return a fresh cached lookup payload, or None if missing/stale/corrupt."""
    row = db.get(IsbnLookupCache, isbn_13)
    if row is None:
        return None
    if row.fetched_at is not None:
        fetched = row.fetched_at
        if fetched.tzinfo is not None:
            fetched = fetched.astimezone(UTC).replace(tzinfo=None)
        if datetime.now(UTC).replace(tzinfo=None) - fetched > ISBN_CACHE_MAX_AGE:
            return None
    try:
        return IsbnLookup.model_validate(json.loads(row.payload))
    except (ValueError, ValidationError):
        # Corrupt cache should never break lookups; just refetch.
        return None


def save_cached_isbn_lookup(db: Session, result: IsbnLookup) -> None:
    """Store or refresh one lookup result, keyed by normalized ISBN-13."""
    row = db.get(IsbnLookupCache, result.isbn_13)
    payload = result.model_dump_json()
    if row is None:
        db.add(IsbnLookupCache(isbn_13=result.isbn_13, source=result.source, payload=payload))
    else:
        row.source = result.source
        row.payload = payload
        row.fetched_at = datetime.now(UTC).replace(tzinfo=None)
    db.commit()
