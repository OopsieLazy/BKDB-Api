"""One-time importer from the original single-file bookshelf.db schema.

The old main.py created these tables:
    author_information, book_store, images, ddc_class, ddc_division, ddc_section

The new app uses:
    authors, books, book_images, ddc_classes, ddc_divisions, ddc_sections

Usage (from the repo root):
    python scripts/migrate_legacy_db.py path\\to\\old\\bookshelf.db --output bookshelf.db
    python scripts/migrate_legacy_db.py path\\to\\old\\bookshelf.db --output bookshelf.db --force

Safety rules:
  * The old database is opened read-only and is never changed.
  * The output path must be different from the old file.
  * An existing output file is refused unless --force is passed.
  * Dewey classes/divisions come from the corrected seed (fixes the old 200s
    labels), not from the old table rows.
  * Invalid old rows (missing author, unknown division, empty title) are
    skipped and listed as warnings instead of crashing the whole import.
"""

from __future__ import annotations

import argparse
import re
import sqlite3
import sys
from dataclasses import asdict, dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

# Allow running this file directly (`python scripts/migrate_legacy_db.py`)
# without installing the package: make the repo root importable.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine, func, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.database import Base  # noqa: E402
from app.models import (  # noqa: E402
    DEFAULT_PROFILE_ID,
    Author,
    Book,
    BookImage,
    DeweyClass,
    DeweyDivision,
    Profile,
    ReadingEntry,
)
from app.seed import seed_dewey  # noqa: E402

LEGACY_TABLES = (
    "ddc_class",
    "ddc_division",
    "ddc_section",
    "author_information",
    "book_store",
    "images",
)


@dataclass
class MigrationReport:
    """Counts and warnings from one migration run."""

    dewey_classes: int = 0
    dewey_divisions: int = 0
    authors_mapped: int = 0
    books_imported: int = 0
    images_imported: int = 0
    skipped: int = 0
    warnings: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _connect_read_only(path: Path) -> sqlite3.Connection:
    """Open the old database read-only so a bug can never edit the owner's file."""
    uri = f"{path.resolve().as_uri()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _parse_date(value: Any, book_id: Any, report: MigrationReport) -> date | None:
    """Best-effort parse of old date text; warn and skip bad values."""
    if value is None or value == "":
        return None
    if isinstance(value, str):
        text = value.strip()
        try:
            return date.fromisoformat(text)
        except ValueError:
            # The old untyped SQLite column sometimes stored just a year.
            if re.fullmatch(r"\d{4}", text):
                return date(int(text), 1, 1)
    report.warnings.append(
        f"Book {book_id}: could not parse date_published={value!r}; stored as NULL."
    )
    return None


def _parse_datetime(value: Any, default: datetime | None) -> datetime | None:
    """Convert old SQLite timestamps to naive UTC datetimes for SQLAlchemy."""
    if value is None or value == "":
        return default
    if isinstance(value, datetime):
        return (
            value.replace(tzinfo=None)
            if value.tzinfo is None
            else value.astimezone(UTC).replace(tzinfo=None)
        )
    text = str(value).strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return default
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(UTC).replace(tzinfo=None)
    return parsed


def migrate_legacy_db(
    legacy_path: str | Path,
    output_path: str | Path,
    *,
    force: bool = False,
) -> MigrationReport:
    """Copy an old bookshelf.db into the new schema and return a report."""
    legacy = Path(legacy_path)
    output = Path(output_path)
    if not legacy.is_file():
        raise FileNotFoundError(f"No legacy database found at {legacy.resolve()}")
    if legacy.resolve() == output.resolve():
        raise ValueError("Output must be a different file; the original DB is never changed.")
    if output.exists() and not force:
        raise FileExistsError(f"Output already exists: {output}. Pass --force to replace it.")
    if output.exists():
        output.unlink()

    output.parent.mkdir(parents=True, exist_ok=True)
    report = MigrationReport()

    legacy_conn = _connect_read_only(legacy)
    try:
        tables = {
            row[0]
            for row in legacy_conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        }
        if not any(table in tables for table in LEGACY_TABLES):
            raise ValueError(
                f"{legacy} does not look like a legacy bookshelf DB "
                f"(expected one of: {', '.join(LEGACY_TABLES)})"
            )

        target_url = f"sqlite:///{output.resolve().as_posix()}"
        target_engine = create_engine(target_url, connect_args={"check_same_thread": False})
        try:
            Base.metadata.create_all(bind=target_engine)
            now = datetime.now(UTC).replace(tzinfo=None, microsecond=0)

            with Session(target_engine) as db:
                # Seed corrected Dewey data instead of copying the old 200s rows.
                seed_dewey(db)
                if db.get(Profile, DEFAULT_PROFILE_ID) is None:
                    db.add(Profile(id=DEFAULT_PROFILE_ID, name="Owner"))
                    db.flush()
                report.dewey_classes = db.scalar(select(func.count()).select_from(DeweyClass)) or 0
                report.dewey_divisions = (
                    db.scalar(select(func.count()).select_from(DeweyDivision)) or 0
                )

                # --- Authors: map old ids -> new ids; reuse names ignoring case
                author_map: dict[Any, int] = {}
                if "author_information" in tables:
                    author_rows = legacy_conn.execute(
                        "SELECT author_id, author_name FROM author_information ORDER BY author_id"
                    ).fetchall()
                    for old_author_id, old_name in author_rows:
                        name = (old_name or "").strip()
                        if not name:
                            report.skipped += 1
                            report.warnings.append(f"Author {old_author_id}: empty name; skipped.")
                            continue
                        author = db.scalar(
                            select(Author).where(func.lower(Author.name) == name.lower())
                        )
                        if author is None:
                            author = Author(name=name)
                            db.add(author)
                            db.flush()
                        author_map[old_author_id] = author.id
                    db.commit()
                    report.authors_mapped = len(author_map)

                # --- Books: map old ids -> new ids; skip invalid rows
                book_map: dict[Any, int] = {}
                if "book_store" in tables:
                    book_rows = legacy_conn.execute(
                        "SELECT book_id, division_id, book_title, book_synopsis, "
                        "date_published, author_id, created_at, updated_at "
                        "FROM book_store ORDER BY book_id"
                    ).fetchall()
                    for row in book_rows:
                        (
                            old_book_id,
                            division_id,
                            old_title,
                            old_synopsis,
                            old_date,
                            old_author_id,
                            old_created_at,
                            old_updated_at,
                        ) = row
                        title = (old_title or "").strip()
                        if not title:
                            report.skipped += 1
                            report.warnings.append(f"Book {old_book_id}: empty title; skipped.")
                            continue
                        if division_id is None or db.get(DeweyDivision, division_id) is None:
                            report.skipped += 1
                            report.warnings.append(
                                f"Book {old_book_id}: unknown Dewey division "
                                f"{division_id!r}; skipped."
                            )
                            continue
                        if old_author_id not in author_map:
                            report.skipped += 1
                            report.warnings.append(
                                f"Book {old_book_id}: author {old_author_id!r} missing; skipped."
                            )
                            continue

                        synopsis = old_synopsis if old_synopsis not in (None, "") else None
                        created_at = _parse_datetime(old_created_at, now)
                        updated_at = (
                            _parse_datetime(old_updated_at, None)
                            if old_updated_at not in (None, "")
                            else None
                        )
                        book = Book(
                            title=title,
                            synopsis=synopsis,
                            date_published=_parse_date(old_date, old_book_id, report),
                            author_id=author_map[old_author_id],
                            division_id=division_id,
                            created_at=created_at,
                            updated_at=updated_at,
                        )
                        db.add(book)
                        db.flush()
                        book_map[old_book_id] = book.id
                        report.books_imported += 1
                    db.commit()

                # --- Images: keep only rows whose book was imported
                if "images" in tables:
                    image_rows = legacy_conn.execute(
                        "SELECT id, image_path, book_id FROM images ORDER BY id"
                    ).fetchall()
                    for image_id, image_path, old_book_id in image_rows:
                        path_text = (image_path or "").strip() if image_path else ""
                        if not path_text or old_book_id not in book_map:
                            report.skipped += 1
                            report.warnings.append(
                                f"Image {image_id}: missing path or unknown book "
                                f"{old_book_id!r}; skipped."
                            )
                            continue
                        db.add(BookImage(book_id=book_map[old_book_id], image_path=path_text))
                        report.images_imported += 1
                    db.commit()

                # Every imported book gets a default-profile reading entry.
                existing_reading_book_ids = set(db.scalars(select(ReadingEntry.book_id)))
                for new_book_id in book_map.values():
                    if new_book_id not in existing_reading_book_ids:
                        db.add(
                            ReadingEntry(
                                profile_id=DEFAULT_PROFILE_ID,
                                book_id=new_book_id,
                                status="want_to_read",
                                owned_copies=1,
                                read_count=0,
                            )
                        )
                db.commit()
        finally:
            target_engine.dispose()
    finally:
        legacy_conn.close()

    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Migrate an old single-file bookshelf.db to the new schema."
    )
    parser.add_argument("legacy_db", help="Path to the original bookshelf.db")
    parser.add_argument(
        "--output",
        default="bookshelf.db",
        help="Path for the new database (default: ./bookshelf.db)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace the output file if it already exists.",
    )
    args = parser.parse_args(argv)

    try:
        report = migrate_legacy_db(args.legacy_db, args.output, force=args.force)
    except (FileNotFoundError, FileExistsError, ValueError) as exc:
        print(f"Migration failed: {exc}", file=sys.stderr)
        return 1

    print("Migration complete:")
    print(f"  Dewey classes seeded:  {report.dewey_classes}")
    print(f"  Dewey divisions seeded: {report.dewey_divisions}")
    print(f"  Authors mapped:        {report.authors_mapped}")
    print(f"  Books imported:        {report.books_imported}")
    print(f"  Images imported:       {report.images_imported}")
    print(f"  Rows skipped:          {report.skipped}")
    for warning in report.warnings:
        print(f"  Warning: {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
