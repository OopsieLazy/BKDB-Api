"""Database tables as Python classes (SQLAlchemy 2.x).

One class = one table; one attribute = one column. SQLAlchemy creates the
tables from these classes at startup, so the code and database stay in sync.

Reading a column line:
    title: Mapped[str] = mapped_column(String(300), index=True)
    ^name  ^type         ^database details: max 300 chars, indexed for search

    Mapped[str]        -> NOT NULL (required)
    Mapped[str | None] -> nullable (optional)

Relationships are shortcuts: `book.author.name` instead of manually looking up
the author by author_id.
"""

from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

DEFAULT_PROFILE_ID = 1

# --- Dewey Decimal reference data ------------------------------------------


class DeweyClass(Base):
    """The ten main classes: 000, 100 ... 900 (old table: ddc_class)."""

    __tablename__ = "ddc_classes"

    # autoincrement=False because the DDC number itself is the key (e.g. 500).
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    label: Mapped[str] = mapped_column(String(120))

    # One class has many divisions; order_by keeps them sorted 500, 510, ...
    divisions: Mapped[list["DeweyDivision"]] = relationship(
        back_populates="dewey_class", order_by="DeweyDivision.id"
    )


class DeweyDivision(Base):
    """The hundred divisions: 000, 010 ... 990 (old table: ddc_division)."""

    __tablename__ = "ddc_divisions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    class_id: Mapped[int] = mapped_column(ForeignKey("ddc_classes.id"), index=True)
    label: Mapped[str] = mapped_column(String(120))

    dewey_class: Mapped[DeweyClass] = relationship(back_populates="divisions")
    sections: Mapped[list["DeweySection"]] = relationship(back_populates="division")
    books: Mapped[list["Book"]] = relationship(back_populates="division")


class DeweySection(Base):
    """The thousand sections (e.g. 516 Geometry). Table exists; not seeded yet."""

    __tablename__ = "ddc_sections"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    division_id: Mapped[int] = mapped_column(ForeignKey("ddc_divisions.id"), index=True)
    label: Mapped[str] = mapped_column(String(160))

    division: Mapped[DeweyDivision] = relationship(back_populates="sections")


# --- Your own library data --------------------------------------------------


class Author(Base):
    """Authors are reused by name, ignoring capitals (old: author_information)."""

    __tablename__ = "authors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, index=True)

    books: Mapped[list["Book"]] = relationship(back_populates="author")


class Book(Base):
    """A book in the library, linked to one author and one Dewey division."""

    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(300), index=True)
    synopsis: Mapped[str | None] = mapped_column(Text)
    date_published: Mapped[date | None] = mapped_column(Date)
    isbn_10: Mapped[str | None] = mapped_column(String(10), index=True)
    isbn_13: Mapped[str | None] = mapped_column(String(13), index=True)
    publisher: Mapped[str | None] = mapped_column(String(200))
    page_count: Mapped[int | None]
    # A cover URL/path only; cover bytes never live in SQLite.
    cover_url: Mapped[str | None] = mapped_column(String(500))
    # Full strict DDC number (e.g. "813.6"); must belong to division_id.
    dewey_number: Mapped[str | None] = mapped_column(String(32))
    # Local library shelving section (e.g. "YA Fiction") and shelf code
    # (e.g. "YA SHU"), separate from the strict DDC number.
    collection: Mapped[str | None] = mapped_column(String(80), index=True)
    call_number: Mapped[str | None] = mapped_column(String(40))
    # Where the physical copy lives at home (room / shelf / box), all optional.
    home_room: Mapped[str | None] = mapped_column(String(80))
    home_shelf: Mapped[str | None] = mapped_column(String(80))
    home_box: Mapped[str | None] = mapped_column(String(80))
    goodreads_book_id: Mapped[int | None] = mapped_column(Integer, index=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("authors.id"), index=True)
    division_id: Mapped[int] = mapped_column(ForeignKey("ddc_divisions.id"), index=True)
    # The database fills created_at on INSERT; updated_at is bumped on UPDATE.
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(onupdate=func.now())

    author: Mapped[Author] = relationship(back_populates="books")
    division: Mapped[DeweyDivision] = relationship(back_populates="books")
    # Deleting a book deletes its image rows too, so nothing is orphaned.
    images: Mapped[list["BookImage"]] = relationship(
        back_populates="book", cascade="all, delete-orphan"
    )
    readings: Mapped[list["ReadingEntry"]] = relationship(
        back_populates="book", cascade="all, delete-orphan"
    )
    tag_rows: Mapped[list["Tag"]] = relationship(
        secondary="book_tags", back_populates="books", order_by="Tag.name"
    )

    @property
    def reading(self) -> "ReadingEntry | None":
        """Default profile entry for backward compatibility; API uses BookRead.from_book."""
        return next(
            (entry for entry in self.readings if entry.profile_id == DEFAULT_PROFILE_ID),
            self.readings[0] if self.readings else None,
        )

    @property
    def tags(self) -> list[str]:
        """Library-level tag names (shared across profiles), sorted case-insensitively."""
        return sorted((tag.name for tag in self.tag_rows), key=str.casefold)


class BookImage(Base):
    """A cover/photo path or URL (old: images). Never store image bytes here."""

    __tablename__ = "book_images"

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"), index=True)
    image_path: Mapped[str] = mapped_column(String(500))

    book: Mapped[Book] = relationship(back_populates="images")


# --- Library-level tags (M5) ------------------------------------------------


class Tag(Base):
    """A shared catalogue tag, e.g. 'signed' or 'favorites' (not profile-scoped)."""

    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    books: Mapped[list[Book]] = relationship(secondary="book_tags", back_populates="tag_rows")


book_tags = Table(
    "book_tags",
    Base.metadata,
    Column(
        "book_id",
        ForeignKey("books.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "tag_id",
        ForeignKey("tags.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    ),
)


# --- Reading tracker (M3) ---------------------------------------------------


class Profile(Base):
    """A local library profile (M4: name only, no password)."""

    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    shelves: Mapped[list["Shelf"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )
    entries: Mapped[list["ReadingEntry"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )


class Shelf(Base):
    """A custom shelf/tag, e.g. 'favorites' or 'book-club'."""

    __tablename__ = "shelves"
    __table_args__ = (UniqueConstraint("profile_id", "name", name="uq_shelves_profile_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id"), index=True)
    name: Mapped[str] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    profile: Mapped[Profile] = relationship(back_populates="shelves")
    entries: Mapped[list["ReadingEntry"]] = relationship(
        secondary="reading_entry_shelves", back_populates="shelf_rows"
    )


reading_entry_shelves = Table(
    "reading_entry_shelves",
    Base.metadata,
    Column(
        "reading_entry_id",
        ForeignKey("reading_entries.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "shelf_id",
        ForeignKey("shelves.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class ReadingEntry(Base):
    """Per-profile reading state for a book: status, rating, review, shelves, dates."""

    __tablename__ = "reading_entries"
    __table_args__ = (
        UniqueConstraint("profile_id", "book_id", name="uq_reading_entries_profile_book"),
        CheckConstraint(
            "status IN ('want_to_read', 'reading', 'read', 'on_hold', 'dropped')",
            name="ck_reading_entries_status",
        ),
        CheckConstraint(
            "rating IS NULL OR (rating >= 1 AND rating <= 5)",
            name="ck_reading_entries_rating",
        ),
        CheckConstraint(
            "current_page IS NULL OR current_page >= 0",
            name="ck_reading_entries_current_page",
        ),
        CheckConstraint("owned_copies >= 0", name="ck_reading_entries_owned_copies"),
        CheckConstraint("read_count >= 0", name="ck_reading_entries_read_count"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id"), index=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(
        String(20), default="want_to_read", server_default="want_to_read", index=True
    )
    rating: Mapped[int | None] = mapped_column(Integer)
    review: Mapped[str | None] = mapped_column(Text)
    private_notes: Mapped[str | None] = mapped_column(Text)
    date_added: Mapped[date | None] = mapped_column(Date)
    date_started: Mapped[date | None] = mapped_column(Date)
    date_read: Mapped[date | None] = mapped_column(Date)
    current_page: Mapped[int | None] = mapped_column(Integer)
    owned_copies: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    read_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(onupdate=func.now())

    profile: Mapped[Profile] = relationship(back_populates="entries")
    book: Mapped[Book] = relationship(back_populates="readings")
    shelf_rows: Mapped[list[Shelf]] = relationship(
        secondary=reading_entry_shelves, back_populates="entries", order_by="Shelf.name"
    )

    @property
    def shelves(self) -> list[str]:
        return [shelf.name for shelf in self.shelf_rows]


class IsbnLookupCache(Base):
    """Cached provider response for an ISBN, so repeat lookups do not hit the network."""

    __tablename__ = "isbn_lookup_cache"

    isbn_13: Mapped[str] = mapped_column(String(13), primary_key=True)
    source: Mapped[str] = mapped_column(String(40))
    payload: Mapped[str] = mapped_column(Text)
    fetched_at: Mapped[datetime] = mapped_column(server_default=func.now())
