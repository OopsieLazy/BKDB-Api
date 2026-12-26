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
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.isbn import normalize_isbn
from app.models import (
    DEFAULT_PROFILE_ID,
    Author,
    Book,
    BookImage,
    DeweyClass,
    DeweyDivision,
    IsbnLookupCache,
    Profile,
    ReadingEntry,
    Shelf,
    Tag,
    book_tags,
)
from app.schemas import BookCreate, BookUpdate, IsbnLookup, ReadingUpdate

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


# --- Local profiles (M4) ----------------------------------------------------


def list_profiles(db: Session) -> Sequence[Profile]:
    return db.scalars(select(Profile).order_by(Profile.id)).all()


def get_profile(db: Session, profile_id: int) -> Profile | None:
    return db.get(Profile, profile_id)


def _clean_profile_name(name: str) -> str:
    return " ".join(name.split())


def _profile_name_taken(db: Session, name: str, exclude_id: int | None = None) -> bool:
    """Case-insensitive duplicate check across local profile names."""
    stmt = select(Profile.id).where(func.lower(Profile.name) == name.lower())
    if exclude_id is not None:
        stmt = stmt.where(Profile.id != exclude_id)
    return db.scalar(stmt) is not None


def create_profile(db: Session, name: str) -> Profile:
    """Create a local profile and give every existing book a default entry."""
    clean = _clean_profile_name(name)
    if _profile_name_taken(db, clean):
        raise ValueError("A profile with that name already exists.")
    profile = Profile(name=clean)
    db.add(profile)
    db.flush()
    # One reading entry per book keeps each profile's checklist complete;
    # creating a profile is a deliberate local action, so this backfill is OK.
    for book_id in db.scalars(select(Book.id).order_by(Book.id)).all():
        db.add(
            ReadingEntry(
                profile_id=profile.id,
                book_id=book_id,
                status="want_to_read",
                owned_copies=1,
                read_count=0,
            )
        )
    db.commit()
    db.refresh(profile)
    return profile


def update_profile(db: Session, profile: Profile, name: str) -> Profile:
    """Rename a local profile; case-insensitive names stay unique."""
    clean = _clean_profile_name(name)
    if _profile_name_taken(db, clean, exclude_id=profile.id):
        raise ValueError("A profile with that name already exists.")
    profile.name = clean
    db.commit()
    db.refresh(profile)
    return profile


def delete_profile(db: Session, profile: Profile) -> None:
    """Delete a custom profile and its reading/shelf data; books stay shared."""
    if profile.id == DEFAULT_PROFILE_ID:
        raise ValueError("The default profile cannot be deleted.")
    remaining = db.scalar(select(func.count()).select_from(Profile)) or 0
    if remaining <= 1:
        raise ValueError("At least one profile is required.")
    db.delete(profile)
    db.commit()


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
    """Starting point for book queries: eager-load relationships used in JSON.

    joinedload pulls author/division in the same query; selectinload loads all
    reading entries and their shelves in two extra queries instead of one per
    book (avoiding N+1 on list responses).
    """
    return select(Book).options(
        joinedload(Book.author),
        joinedload(Book.division),
        selectinload(Book.readings).selectinload(ReadingEntry.shelf_rows),
        selectinload(Book.tag_rows),
    )


def get_book(db: Session, book_id: int) -> Book | None:
    return db.scalar(_book_query().where(Book.id == book_id))


def list_books(
    db: Session,
    *,
    search: str | None = None,
    author_id: int | None = None,
    division_id: int | None = None,
    collection: str | None = None,
    reading_status: str | None = None,
    tag: str | None = None,
    profile_id: int = DEFAULT_PROFILE_ID,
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
                Book.home_room.ilike(pattern, escape="\\"),
                Book.home_shelf.ilike(pattern, escape="\\"),
                Book.home_box.ilike(pattern, escape="\\"),
                Book.tag_rows.any(Tag.name.ilike(pattern, escape="\\")),
            )
        )
    if author_id is not None:
        stmt = stmt.where(Book.author_id == author_id)
    if division_id is not None:
        stmt = stmt.where(Book.division_id == division_id)
    if collection and collection.strip():
        stmt = stmt.where(func.lower(Book.collection) == collection.strip().lower())
    if tag and tag.strip():
        stmt = stmt.where(Book.tag_rows.any(func.lower(Tag.name) == tag.strip().lower()))
    if reading_status:
        stmt = stmt.where(
            Book.readings.any(
                and_(
                    ReadingEntry.profile_id == profile_id,
                    ReadingEntry.status == reading_status,
                )
            )
        )
    stmt = stmt.order_by(Book.title, Book.id).offset(skip).limit(limit)
    return db.scalars(stmt).all()


def list_all_books(db: Session) -> Sequence[Book]:
    """Return every book in title order for exports (no pagination)."""
    return db.scalars(_book_query().order_by(Book.title, Book.id)).all()


def resolve_tags(db: Session, names: Sequence[str]) -> list[Tag]:
    """Reuse tags case-insensitively or create them; preserve first spelling."""
    resolved: list[Tag] = []
    seen: set[str] = set()
    for raw in names:
        clean = " ".join(raw.split())
        if not clean:
            continue
        key = clean.casefold()
        if key in seen:
            continue
        seen.add(key)
        tag = db.scalar(select(Tag).where(func.lower(Tag.name) == clean.lower()))
        if tag is None:
            tag = Tag(name=clean)
            db.add(tag)
            db.flush()
        resolved.append(tag)
    return resolved


def list_tags(db: Session) -> Sequence[Tag]:
    """Tags currently attached to at least one book, alphabetical case-insensitive."""
    stmt = (
        select(Tag)
        .join(book_tags, Tag.id == book_tags.c.tag_id)
        .distinct()
        .order_by(func.lower(Tag.name), Tag.id)
    )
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
        home_room=data.home_room,
        home_shelf=data.home_shelf,
        home_box=data.home_box,
        author=author,
        division=division,
    )
    db.add(book)
    if data.tags:
        book.tag_rows = resolve_tags(db, data.tags)
    # Every book gets a default "want to read" entry for each local profile.
    db.flush()
    create_book_reading_entries(db, book)
    # Saves the author (if new), book, and reading entries together, or neither.
    db.commit()
    db.refresh(book)
    # Re-read with eager loads so response serialization never needs a lazy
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
    if "tags" in changes:
        book.tag_rows = resolve_tags(db, changes.pop("tags") or [])
    for field, value in changes.items():
        setattr(book, field, value)
    db.commit()
    db.refresh(book)
    return get_book(db, book.id) or book


def update_book_cover(db: Session, book: Book, cover_url: str | None) -> Book:
    """Set or clear a book's cover URL and return the eagerly loaded row."""
    book.cover_url = cover_url
    db.commit()
    db.refresh(book)
    return get_book(db, book.id) or book


def delete_book(db: Session, book: Book) -> None:
    """Delete one book; images go with it through the model cascade."""
    db.delete(book)
    db.commit()


# --- Reading tracker (M3) ---------------------------------------------------


def create_book_reading_entries(db: Session, book: Book) -> None:
    """Give every local profile a default reading entry for a new book."""
    profile_ids = db.scalars(select(Profile.id).order_by(Profile.id)).all()
    for profile_id in profile_ids:
        db.add(
            ReadingEntry(
                profile_id=profile_id,
                book_id=book.id,
                status="want_to_read",
                owned_copies=1,
                read_count=0,
            )
        )
    db.flush()


def get_or_create_reading_entry(
    db: Session, book: Book, profile_id: int = DEFAULT_PROFILE_ID
) -> ReadingEntry:
    """Return the profile's reading entry, creating a default one if missing."""
    entry = next((item for item in book.readings if item.profile_id == profile_id), None)
    if entry is None:
        # A brand-new entry added through another path may not be in the
        # relationship yet; one query keeps this safe before creating one.
        entry = db.scalar(
            select(ReadingEntry).where(
                ReadingEntry.profile_id == profile_id,
                ReadingEntry.book_id == book.id,
            )
        )
    if entry is None:
        entry = ReadingEntry(
            profile_id=profile_id,
            book_id=book.id,
            status="want_to_read",
            owned_copies=1,
            read_count=0,
        )
        db.add(entry)
        db.flush()
    return entry


def get_or_create_shelf(db: Session, name: str, profile_id: int = DEFAULT_PROFILE_ID) -> Shelf:
    """Find a shelf case-insensitively or create it with the given display name."""
    clean = " ".join(name.split())
    shelf = db.scalar(
        select(Shelf).where(
            Shelf.profile_id == profile_id,
            func.lower(Shelf.name) == clean.lower(),
        )
    )
    if shelf is None:
        shelf = Shelf(profile_id=profile_id, name=clean)
        db.add(shelf)
        db.flush()
    return shelf


def resolve_shelves(
    db: Session, names: Sequence[str], profile_id: int = DEFAULT_PROFILE_ID
) -> list[Shelf]:
    """Turn shelf names into rows, preserving order and ignoring duplicates."""
    resolved: list[Shelf] = []
    seen: set[str] = set()
    for raw in names:
        clean = " ".join(raw.split())
        if not clean or clean.casefold() in seen:
            continue
        seen.add(clean.casefold())
        resolved.append(get_or_create_shelf(db, clean, profile_id))
    return resolved


def update_reading(
    db: Session,
    book: Book,
    data: ReadingUpdate,
    profile_id: int = DEFAULT_PROFILE_ID,
) -> Book:
    """Apply a partial reading-state update to one profile's entry."""
    entry = get_or_create_reading_entry(db, book, profile_id)
    changes = data.model_dump(exclude_unset=True)
    shelf_names = changes.pop("shelves", None)
    for field, value in changes.items():
        setattr(entry, field, value)
    if "shelves" in data.model_fields_set:
        entry.shelf_rows = resolve_shelves(db, shelf_names or [], profile_id)
    entry.updated_at = datetime.now(UTC).replace(tzinfo=None)
    db.commit()
    return get_book(db, book.id) or book


def find_book_for_import(
    db: Session,
    *,
    goodreads_book_id: int | None,
    isbn_13: str | None,
    isbn_10: str | None,
    title: str,
    author_name: str,
) -> Book | None:
    """Match an imported row to an existing book by Goodreads ID, ISBN, or title+author."""
    if goodreads_book_id is not None:
        book = db.scalar(_book_query().where(Book.goodreads_book_id == goodreads_book_id))
        if book is not None:
            return book
    if isbn_13:
        book = db.scalar(_book_query().where(Book.isbn_13 == isbn_13))
        if book is not None:
            return book
    if isbn_10:
        book = db.scalar(_book_query().where(Book.isbn_10 == isbn_10))
        if book is not None:
            return book
    return db.scalar(
        _book_query()
        .where(func.lower(Book.title) == title.lower())
        .where(Book.author.has(func.lower(Author.name) == author_name.lower()))
    )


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
