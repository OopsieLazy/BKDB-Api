"""Pydantic schemas: the shape of JSON going in and out of the API.

Input and output are deliberately separate:

  BookCreate - what a client sends to create a book (POST body)
  BookUpdate - what a client sends to change some fields (PATCH body)
  BookRead   - what the API sends back (every GET/POST/PATCH response)

FastAPI validates request bodies against these classes before your endpoint
runs. Bad input gets a 422 naming the field; a database column added later
never leaks into responses unless it is added here on purpose.
"""

import re
from datetime import date, datetime
from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator

from app.covers import LOCAL_COVER_RE
from app.isbn import normalize_isbn

READING_STATUSES = ("want_to_read", "reading", "read", "on_hold", "dropped")
ReadingStatus = Literal["want_to_read", "reading", "read", "on_hold", "dropped"]


def _check_isbn(value: str | None) -> str | None:
    """Validate an ISBN at the API edge; blank strings mean 'not provided'."""
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    normalize_isbn(cleaned)  # raises ValueError -> FastAPI 422 naming this field
    return cleaned


def _check_cover_url(value: str | None) -> str | None:
    """Accept only http(s) URLs for covers, never local file or script schemes."""
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) > 500:
        raise ValueError("cover_url must be 500 characters or fewer")
    if LOCAL_COVER_RE.fullmatch(cleaned):
        return cleaned
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("cover_url must be an http(s) URL or local cover path")
    return cleaned


def _check_dewey_number(value: str | None) -> str | None:
    """Strict DDC number: three digits plus an optional decimal (e.g. 813.6)."""
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) > 32 or not re.fullmatch(r"\d{3}(?:\.\d+)?", cleaned):
        raise ValueError("dewey_number must be 3 digits with optional decimal, e.g. 813.6")
    return cleaned


def _check_collection(value: str | None) -> str | None:
    """Local shelving section label (e.g. 'YA Fiction'); tidy whitespace."""
    if value is None:
        return None
    cleaned = " ".join(value.split())
    if not cleaned:
        return None
    if len(cleaned) > 80:
        raise ValueError("collection must be 80 characters or fewer")
    return cleaned


def _check_call_number(value: str | None) -> str | None:
    """Local shelf code (e.g. 'FIC SHU', 'YA SHU'); uppercase and tidy."""
    if value is None:
        return None
    cleaned = " ".join(value.upper().split())
    if not cleaned:
        return None
    if len(cleaned) > 40:
        raise ValueError("call_number must be 40 characters or fewer")
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9 .'-]*", cleaned):
        raise ValueError(
            "call_number may use letters, digits, spaces, periods, hyphens and apostrophes"
        )
    return cleaned


def _check_location_part(value: str | None, field: str) -> str | None:
    """Tidy one optional home-location field (room, shelf, or box)."""
    if value is None:
        return None
    cleaned = " ".join(value.split())
    if not cleaned:
        return None
    if len(cleaned) > 80:
        raise ValueError(f"{field} must be 80 characters or fewer")
    return cleaned


def _check_tags(value: list[str] | None) -> list[str] | None:
    """Tidy comma-separated tag names; trim/dedupe case-insensitively."""
    if value is None:
        return None
    cleaned: list[str] = []
    seen: set[str] = set()
    for raw in value:
        name = " ".join(raw.split())
        if not name:
            continue
        if len(name) > 40:
            raise ValueError("tag names must be 40 characters or fewer")
        key = name.casefold()
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(name)
    if len(cleaned) > 30:
        raise ValueError("at most 30 tags per book")
    return cleaned


# --- Dewey (output only) ----------------------------------------------------


class DivisionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    label: str
    class_id: int

    @computed_field
    @property
    def code(self) -> str:
        """Zero-padded display code: 10 -> "010", 0 -> "000"."""
        return f"{self.id:03d}"


class DeweyClassRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    label: str
    divisions: list[DivisionRead]

    @computed_field
    @property
    def code(self) -> str:
        return f"{self.id:03d}"


# --- Profiles (M4; local, no passwords) ------------------------------------


def _check_profile_name(value: str) -> str:
    """Tidy a local profile name and reject blanks/overlong values."""
    cleaned = " ".join(value.split())
    if not cleaned:
        raise ValueError("profile name cannot be blank")
    if len(cleaned) > 80:
        raise ValueError("profile name must be 80 characters or fewer")
    return cleaned


class ProfileCreate(BaseModel):
    """Body for POST /api/profiles (local profile, no password)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=80)

    @field_validator("name")
    @classmethod
    def _clean_name(cls, value: str) -> str:
        return _check_profile_name(value)


class ProfileUpdate(ProfileCreate):
    """Body for PATCH /api/profiles/{id}; renames the local profile."""


class ProfileRead(BaseModel):
    """A local profile; readings/shelves are scoped to its id."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime

    @computed_field
    @property
    def is_default(self) -> bool:
        """The migrated default profile (id 1) cannot be deleted."""
        return self.id == 1


# --- Authors (output only) --------------------------------------------------


class AuthorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class IsbnLookup(BaseModel):
    """Metadata returned by an ISBN provider lookup (not stored as a book yet)."""

    title: str
    author_name: str
    synopsis: str | None = None
    date_published: date | None = None
    publisher: str | None = None
    page_count: int | None = None
    isbn_10: str | None = None
    isbn_13: str
    cover_url: str | None = None
    source: str  # "open_library" or "google_books"


class BookLookupCandidate(BaseModel):
    """One matching edition from a title/author search (for cover/ISBN prefill)."""

    title: str
    author_name: str
    synopsis: str | None = None
    date_published: date | None = None
    publisher: str | None = None
    page_count: int | None = None
    isbn_10: str | None = None
    isbn_13: str | None = None
    cover_url: str | None = None
    source: str  # "open_library" or "google_books"


# --- Books ------------------------------------------------------------------


class BookCreate(BaseModel):
    """The body of POST /api/books."""

    model_config = ConfigDict(
        # Trim spaces from every string first, so "   " counts as empty.
        str_strip_whitespace=True,
        json_schema_extra={
            "example": {
                "title": "The Joy of x",
                "synopsis": "A guided tour of math, from one to infinity.",
                "date_published": "2012-10-02",
                "author_name": "Steven Strogatz",
                "division_id": 510,
            }
        },
    )

    title: str = Field(min_length=1, max_length=300)
    synopsis: str | None = Field(default=None, max_length=5000)
    date_published: date | None = None
    # Raw ISBN from the user; validated here and normalized in crud.py.
    isbn: str | None = Field(default=None, max_length=32)
    publisher: str | None = Field(default=None, max_length=200)
    page_count: int | None = Field(default=None, ge=1, le=20000)
    cover_url: str | None = None
    dewey_number: str | None = None
    collection: str | None = None
    call_number: str | None = None
    home_room: str | None = None
    home_shelf: str | None = None
    home_box: str | None = None
    tags: list[str] | None = None
    # The client sends an author NAME; crud.py finds or creates the row.
    author_name: str = Field(min_length=1, max_length=200)
    # 0..990 covers every real division; the router checks that the row exists.
    division_id: int = Field(ge=0, le=990)

    @field_validator("isbn")
    @classmethod
    def _validate_isbn(cls, value: str | None) -> str | None:
        return _check_isbn(value)

    @field_validator("cover_url")
    @classmethod
    def _validate_cover_url(cls, value: str | None) -> str | None:
        return _check_cover_url(value)

    @field_validator("dewey_number")
    @classmethod
    def _validate_dewey_number(cls, value: str | None) -> str | None:
        return _check_dewey_number(value)

    @field_validator("collection")
    @classmethod
    def _validate_collection(cls, value: str | None) -> str | None:
        return _check_collection(value)

    @field_validator("call_number")
    @classmethod
    def _validate_call_number(cls, value: str | None) -> str | None:
        return _check_call_number(value)

    @field_validator("home_room")
    @classmethod
    def _validate_home_room(cls, value: str | None) -> str | None:
        return _check_location_part(value, "home_room")

    @field_validator("home_shelf")
    @classmethod
    def _validate_home_shelf(cls, value: str | None) -> str | None:
        return _check_location_part(value, "home_shelf")

    @field_validator("home_box")
    @classmethod
    def _validate_home_box(cls, value: str | None) -> str | None:
        return _check_location_part(value, "home_box")

    @field_validator("tags")
    @classmethod
    def _validate_tags(cls, value: list[str] | None) -> list[str] | None:
        return _check_tags(value)


class BookUpdate(BaseModel):
    """The body of PATCH /api/books/{id}; send only fields you want to change."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=1, max_length=300)
    synopsis: str | None = Field(default=None, max_length=5000)
    date_published: date | None = None
    isbn: str | None = Field(default=None, max_length=32)
    publisher: str | None = Field(default=None, max_length=200)
    page_count: int | None = Field(default=None, ge=1, le=20000)
    cover_url: str | None = None
    dewey_number: str | None = None
    collection: str | None = None
    call_number: str | None = None
    home_room: str | None = None
    home_shelf: str | None = None
    home_box: str | None = None
    tags: list[str] | None = None
    author_name: str | None = Field(default=None, min_length=1, max_length=200)
    division_id: int | None = Field(default=None, ge=0, le=990)

    # Required fields can be omitted in a PATCH, but sending explicit null is
    # rejected: a book cannot lose its title, author, or division.
    @field_validator("title", "author_name", "division_id")
    @classmethod
    def _not_null(cls, value):
        if value is None:
            raise ValueError("cannot be null")
        return value

    @field_validator("isbn")
    @classmethod
    def _validate_isbn(cls, value: str | None) -> str | None:
        return _check_isbn(value)

    @field_validator("cover_url")
    @classmethod
    def _validate_cover_url(cls, value: str | None) -> str | None:
        return _check_cover_url(value)

    @field_validator("dewey_number")
    @classmethod
    def _validate_dewey_number(cls, value: str | None) -> str | None:
        return _check_dewey_number(value)

    @field_validator("collection")
    @classmethod
    def _validate_collection(cls, value: str | None) -> str | None:
        return _check_collection(value)

    @field_validator("call_number")
    @classmethod
    def _validate_call_number(cls, value: str | None) -> str | None:
        return _check_call_number(value)

    @field_validator("home_room")
    @classmethod
    def _validate_home_room(cls, value: str | None) -> str | None:
        return _check_location_part(value, "home_room")

    @field_validator("home_shelf")
    @classmethod
    def _validate_home_shelf(cls, value: str | None) -> str | None:
        return _check_location_part(value, "home_shelf")

    @field_validator("home_box")
    @classmethod
    def _validate_home_box(cls, value: str | None) -> str | None:
        return _check_location_part(value, "home_box")

    @field_validator("tags")
    @classmethod
    def _validate_tags(cls, value: list[str] | None) -> list[str] | None:
        return _check_tags(value)


class TagRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class ReadingRead(BaseModel):
    """Per-profile reading state returned inside BookRead / reading updates."""

    model_config = ConfigDict(from_attributes=True)

    status: ReadingStatus
    rating: int | None
    review: str | None
    private_notes: str | None
    date_added: date | None
    date_started: date | None
    date_read: date | None
    current_page: int | None
    owned_copies: int
    read_count: int
    shelves: list[str]
    updated_at: datetime | None


class ReadingUpdate(BaseModel):
    """PATCH /api/books/{id}/reading; send only the fields to change."""

    model_config = ConfigDict(str_strip_whitespace=False)

    status: ReadingStatus | None = None
    rating: int | None = Field(default=None, ge=1, le=5)
    review: str | None = Field(default=None, max_length=50000)
    private_notes: str | None = Field(default=None, max_length=50000)
    date_added: date | None = None
    date_started: date | None = None
    date_read: date | None = None
    current_page: int | None = Field(default=None, ge=0, le=20000)
    owned_copies: int | None = Field(default=None, ge=0, le=999)
    read_count: int | None = Field(default=None, ge=0, le=999)
    shelves: list[str] | None = None

    @field_validator("status", "owned_copies", "read_count")
    @classmethod
    def _not_null(cls, value):
        if value is None:
            raise ValueError("cannot be null")
        return value

    @field_validator("review", "private_notes")
    @classmethod
    def _blank_text_to_none(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            return None
        return value

    @field_validator("shelves")
    @classmethod
    def _clean_shelves(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        cleaned: list[str] = []
        seen: set[str] = set()
        for raw in value:
            name = " ".join(raw.split())
            if not name:
                continue
            if len(name) > 40:
                raise ValueError("shelf names must be 40 characters or fewer")
            key = name.casefold()
            if key not in seen:
                seen.add(key)
                cleaned.append(name)
        if len(cleaned) > 30:
            raise ValueError("at most 30 shelves per book")
        return cleaned


class ImportIssue(BaseModel):
    row: int
    message: str


class ImportReport(BaseModel):
    dry_run: bool
    total_rows: int
    valid_rows: int
    skipped_rows: int
    created_books: int
    updated_books: int
    errors: list[ImportIssue]
    warnings: list[ImportIssue]


class BookRead(BaseModel):
    """What the API returns for a book: real keys, nested author/division/reading."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    synopsis: str | None
    date_published: date | None
    isbn_10: str | None
    isbn_13: str | None
    publisher: str | None
    page_count: int | None
    cover_url: str | None
    dewey_number: str | None
    collection: str | None
    call_number: str | None
    home_room: str | None = None
    home_shelf: str | None = None
    home_box: str | None = None
    tags: list[str] = Field(default_factory=list)
    goodreads_book_id: int | None = None
    reading: ReadingRead | None = None
    author: AuthorRead
    division: DivisionRead
    created_at: datetime
    updated_at: datetime | None

    @classmethod
    def from_book(cls, book: Any, profile_id: int = 1) -> "BookRead":
        """Serialize one book with the reading entry for the selected profile.

        The ORM `Book.reading` property only knows the default profile; this
        method keeps one response shape while switching profiles per request.
        """
        resolved = cls.model_validate(book)
        entry = next(
            (item for item in book.readings if item.profile_id == profile_id),
            None,
        )
        resolved.reading = ReadingRead.model_validate(entry) if entry is not None else None
        return resolved
