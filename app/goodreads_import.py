"""Validated, idempotent Goodreads Export Library CSV import.

Goodreads no longer offers a public API. Its supported export is a CSV with
columns such as Book Id, Title, Author, ISBN, ISBN13, My Rating, Publisher,
Number of Pages, Year Published, Date Read, Date Added, Bookshelves, Exclusive
Shelf, My Review, Private Notes, Read Count, Owned Copies. This service parses
rows with clear per-row errors/warnings, matches existing books by Goodreads
ID -> ISBN -> title+author, and updates reading entries/shelves instead of
creating duplicate books on re-import.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import UTC, date, datetime

from sqlalchemy.orm import Session

from app import crud
from app.isbn import normalize_isbn
from app.models import DEFAULT_PROFILE_ID, Book
from app.schemas import ImportIssue, ImportReport

MAX_CSV_BYTES = 5 * 1024 * 1024
STATUS_BY_EXCLUSIVE_SHELF = {
    "to-read": "want_to_read",
    "currently-reading": "reading",
    "read": "read",
}
EXCLUSIVE_SHELF_NAMES = {"to-read", "currently-reading", "read"}


@dataclass
class ParsedRow:
    row_number: int
    title: str
    author_name: str
    goodreads_book_id: int | None
    isbn_10: str | None
    isbn_13: str | None
    date_published: date | None
    publisher: str | None
    page_count: int | None
    status: str
    rating: int | None
    review: str | None
    private_notes: str | None
    date_added: date | None
    date_read: date | None
    owned_copies: int
    read_count: int
    shelves: list[str]


def _text(value: str | None, limit: int) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    return cleaned[:limit]


def _int(value: str | None) -> int | None:
    if value is None:
        return None
    cleaned = value.strip().replace(",", "")
    if not cleaned:
        return None
    try:
        return int(cleaned)
    except ValueError:
        return None


def _parse_date(value: str | None) -> date | None:
    if not value or not value.strip():
        return None
    text = value.strip()
    for fmt in ("%Y/%m/%d", "%Y-%m-%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def _parse_year(value: str | None) -> date | None:
    year = _int(value)
    if year is not None and 1000 <= year <= 2100:
        return date(year, 1, 1)
    return None


def _parse_isbn_fields(
    row: dict[str, str], row_number: int, warnings: list[ImportIssue]
) -> tuple[str | None, str | None]:
    for column in ("ISBN13", "ISBN"):
        raw = row.get(column, "").strip()
        if not raw:
            continue
        try:
            pair = normalize_isbn(raw)
        except ValueError:
            warnings.append(ImportIssue(row=row_number, message=f"Ignored invalid {column} value."))
            continue
        return pair.isbn10, pair.isbn13
    return None, None


def _parse_shelves(value: str | None) -> list[str]:
    if not value:
        return []
    shelves: list[str] = []
    seen: set[str] = set()
    for raw in value.split(","):
        name = " ".join(raw.split())
        if not name or name.casefold() in EXCLUSIVE_SHELF_NAMES:
            continue
        name = name[:40]
        key = name.casefold()
        if key in seen:
            continue
        seen.add(key)
        shelves.append(name)
        if len(shelves) >= 30:
            break
    return shelves


def _parse_row(
    raw_row: dict[str, str],
    row_number: int,
    warnings: list[ImportIssue],
) -> ParsedRow:
    row = {str(key).strip(): (value or "") for key, value in raw_row.items() if key}
    title = _text(row.get("Title"), 300)
    author = _text(row.get("Author"), 200)
    if not title:
        raise ValueError("Title is required.")
    if not author:
        raise ValueError("Author is required.")

    isbn_10, isbn_13 = _parse_isbn_fields(row, row_number, warnings)
    goodreads_id = _int(row.get("Book Id"))
    if goodreads_id is not None and goodreads_id < 0:
        goodreads_id = None

    rating = _int(row.get("My Rating"))
    if rating is not None and not (1 <= rating <= 5):
        if rating != 0:
            warnings.append(ImportIssue(row=row_number, message="Ignored rating outside 1-5."))
        rating = None

    date_added = _parse_date(row.get("Date Added"))
    date_read = _parse_date(row.get("Date Read"))
    if row.get("Date Added", "").strip() and date_added is None:
        warnings.append(ImportIssue(row=row_number, message="Ignored unreadable Date Added."))
    if row.get("Date Read", "").strip() and date_read is None:
        warnings.append(ImportIssue(row=row_number, message="Ignored unreadable Date Read."))

    exclusive = row.get("Exclusive Shelf", "").strip().lower()
    status = STATUS_BY_EXCLUSIVE_SHELF.get(exclusive)
    if status is None:
        status = "want_to_read"
        if exclusive:
            warnings.append(
                ImportIssue(
                    row=row_number,
                    message=f"Unknown exclusive shelf '{exclusive}'; used want_to_read.",
                )
            )

    owned = _int(row.get("Owned Copies"))
    if owned is None or not (0 <= owned <= 999):
        owned = 1
    read_count = _int(row.get("Read Count"))
    if read_count is None or not (0 <= read_count <= 999):
        read_count = 0

    return ParsedRow(
        row_number=row_number,
        title=title,
        author_name=author,
        goodreads_book_id=goodreads_id,
        isbn_10=isbn_10,
        isbn_13=isbn_13,
        date_published=_parse_year(row.get("Year Published")),
        publisher=_text(row.get("Publisher"), 200),
        page_count=(
            pages
            if (pages := _int(row.get("Number of Pages"))) is not None and 1 <= pages <= 20000
            else None
        ),
        status=status,
        rating=rating,
        review=_text(row.get("My Review"), 50000),
        private_notes=_text(row.get("Private Notes"), 50000),
        date_added=date_added,
        date_read=date_read,
        owned_copies=owned,
        read_count=read_count,
        shelves=_parse_shelves(row.get("Bookshelves")),
    )


def import_goodreads_csv(
    db: Session,
    raw_bytes: bytes,
    *,
    dry_run: bool,
    division_id: int,
    collection: str | None,
    profile_id: int = DEFAULT_PROFILE_ID,
) -> ImportReport:
    """Parse and optionally import a Goodreads library export."""
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("CSV must be UTF-8 encoded text.") from exc

    reader = csv.DictReader(io.StringIO(text, newline=""))
    headers = {(name or "").strip() for name in (reader.fieldnames or [])}
    if not {"Title", "Author"}.issubset(headers):
        raise ValueError("CSV must be a Goodreads export with Title and Author columns.")

    errors: list[ImportIssue] = []
    warnings: list[ImportIssue] = []
    parsed_rows: list[ParsedRow] = []
    total_rows = 0

    for raw_row in reader:
        if not any((value or "").strip() for value in raw_row.values()):
            continue
        total_rows += 1
        row_number = reader.line_num
        try:
            parsed_rows.append(_parse_row(raw_row, row_number, warnings))
        except ValueError as exc:
            errors.append(ImportIssue(row=row_number, message=str(exc)))

    if dry_run:
        return ImportReport(
            dry_run=True,
            total_rows=total_rows,
            valid_rows=len(parsed_rows),
            skipped_rows=len(errors),
            created_books=0,
            updated_books=0,
            errors=errors,
            warnings=warnings,
        )

    division = crud.get_division(db, division_id)
    if division is None:
        raise ValueError(f"Dewey division {division_id} does not exist.")
    if crud.get_profile(db, profile_id) is None:
        raise ValueError(f"Profile {profile_id} does not exist.")
    created_books = 0
    updated_books = 0

    for row in parsed_rows:
        try:
            book = crud.find_book_for_import(
                db,
                goodreads_book_id=row.goodreads_book_id,
                isbn_13=row.isbn_13,
                isbn_10=row.isbn_10,
                title=row.title,
                author_name=row.author_name,
            )
            if book is None:
                author = crud.get_or_create_author(db, row.author_name)
                book = Book(
                    title=row.title,
                    author=author,
                    division=division,
                    date_published=row.date_published,
                    publisher=row.publisher,
                    page_count=row.page_count,
                    isbn_10=row.isbn_10,
                    isbn_13=row.isbn_13,
                    goodreads_book_id=row.goodreads_book_id,
                    collection=collection,
                )
                db.add(book)
                db.flush()
                crud.create_book_reading_entries(db, book)
                outcome = "created"
            else:
                # Fill missing metadata only; re-import must not overwrite user edits.
                if row.goodreads_book_id is not None and book.goodreads_book_id is None:
                    book.goodreads_book_id = row.goodreads_book_id
                if row.isbn_13 and book.isbn_13 is None:
                    book.isbn_13 = row.isbn_13
                if row.isbn_10 and book.isbn_10 is None:
                    book.isbn_10 = row.isbn_10
                if row.publisher and book.publisher is None:
                    book.publisher = row.publisher
                if row.page_count and book.page_count is None:
                    book.page_count = row.page_count
                if row.date_published and book.date_published is None:
                    book.date_published = row.date_published
                outcome = "updated"

            entry = crud.get_or_create_reading_entry(db, book, profile_id)
            entry.status = row.status
            entry.rating = row.rating
            entry.review = row.review
            entry.private_notes = row.private_notes
            entry.date_added = row.date_added
            entry.date_read = row.date_read
            entry.owned_copies = row.owned_copies
            entry.read_count = row.read_count
            entry.shelf_rows = crud.resolve_shelves(db, row.shelves, profile_id)
            entry.updated_at = datetime.now(UTC).replace(tzinfo=None)
            db.commit()
            if outcome == "created":
                created_books += 1
            else:
                updated_books += 1
        except Exception:  # noqa: BLE001 - one bad row must not abort the import
            db.rollback()
            errors.append(
                ImportIssue(
                    row=row.row_number,
                    message="Could not save this row; check its values and retry.",
                )
            )

    imported = created_books + updated_books
    return ImportReport(
        dry_run=False,
        total_rows=total_rows,
        valid_rows=imported,
        skipped_rows=total_rows - imported,
        created_books=created_books,
        updated_books=updated_books,
        errors=errors,
        warnings=warnings,
    )
