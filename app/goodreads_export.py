"""Goodreads-compatible CSV export of one profile's reading data.

Goodreads' Export Library format has 23 standard columns and only three
exclusive shelves (`to-read`, `currently-reading`, `read`). Bookshelf has five
reading statuses, so `on_hold`/`dropped` export as `to-read` here; use the ZIP
backup (ADR 0017) when you need a lossless copy of every status.
"""

from __future__ import annotations

import csv
import io
from collections.abc import Sequence
from datetime import date

from app.models import DEFAULT_PROFILE_ID, Book, ReadingEntry

# Keep this order aligned with Goodreads Export Library and our importer.
GOODREADS_HEADER = (
    "Book Id",
    "Title",
    "Author",
    "Additional Authors",
    "ISBN",
    "ISBN13",
    "My Rating",
    "Average Rating",
    "Publisher",
    "Binding",
    "Number of Pages",
    "Year Published",
    "Original Publication Year",
    "Date Read",
    "Date Added",
    "Bookshelves",
    "Bookshelves with positions",
    "Exclusive Shelf",
    "My Review",
    "Spoiler",
    "Private Notes",
    "Read Count",
    "Owned Copies",
)

EXCLUSIVE_SHELF_BY_STATUS = {
    "want_to_read": "to-read",
    "reading": "currently-reading",
    "read": "read",
    "on_hold": "to-read",
    "dropped": "to-read",
}


def _date_text(value: date | None) -> str:
    return value.strftime("%Y/%m/%d") if value is not None else ""


def _entry_for(book: Book, profile_id: int) -> ReadingEntry | None:
    return next((entry for entry in book.readings if entry.profile_id == profile_id), None)


def build_goodreads_csv(
    books: Sequence[Book],
    *,
    profile_id: int = DEFAULT_PROFILE_ID,
) -> bytes:
    """Return a UTF-8 (with BOM) Goodreads CSV for the selected profile."""
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(GOODREADS_HEADER)

    for book in books:
        entry = _entry_for(book, profile_id)
        shelves = (
            sorted((shelf.name for shelf in entry.shelf_rows), key=str.casefold) if entry else []
        )
        status = entry.status if entry is not None else "want_to_read"
        writer.writerow(
            [
                book.goodreads_book_id if book.goodreads_book_id is not None else "",
                book.title,
                book.author.name,
                "",
                book.isbn_10 or "",
                book.isbn_13 or "",
                entry.rating if entry is not None and entry.rating is not None else 0,
                "",
                book.publisher or "",
                "",
                book.page_count if book.page_count is not None else "",
                book.date_published.year if book.date_published is not None else "",
                "",
                _date_text(entry.date_read if entry is not None else None),
                _date_text(entry.date_added if entry is not None else None),
                ", ".join(shelves),
                ", ".join(f"{name} (#{index})" for index, name in enumerate(shelves, 1)),
                EXCLUSIVE_SHELF_BY_STATUS.get(status, "to-read"),
                (entry.review or "") if entry is not None else "",
                "no",
                (entry.private_notes or "") if entry is not None else "",
                entry.read_count if entry is not None else 0,
                entry.owned_copies if entry is not None else 1,
            ]
        )

    # utf-8-sig adds a BOM so spreadsheet apps keep accents and leading-zero
    # ISBNs; our own importer accepts it (decode("utf-8-sig")).
    return output.getvalue().encode("utf-8-sig")
