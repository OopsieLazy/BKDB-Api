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

from sqlalchemy import Date, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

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


class BookImage(Base):
    """A cover/photo path or URL (old: images). Never store image bytes here."""

    __tablename__ = "book_images"

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"), index=True)
    image_path: Mapped[str] = mapped_column(String(500))

    book: Mapped[Book] = relationship(back_populates="images")


class IsbnLookupCache(Base):
    """Cached provider response for an ISBN, so repeat lookups do not hit the network."""

    __tablename__ = "isbn_lookup_cache"

    isbn_13: Mapped[str] = mapped_column(String(13), primary_key=True)
    source: Mapped[str] = mapped_column(String(40))
    payload: Mapped[str] = mapped_column(Text)
    fetched_at: Mapped[datetime] = mapped_column(server_default=func.now())
