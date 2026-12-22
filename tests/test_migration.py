"""Tests for the one-time legacy bookshelf.db migration script."""

import hashlib
import sqlite3
from datetime import date

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.models import Author, Book, BookImage, DeweyDivision
from scripts.migrate_legacy_db import migrate_legacy_db

LEGACY_SCHEMA = """
CREATE TABLE book_store (
    book_id INTEGER PRIMARY KEY AUTOINCREMENT,
    division_id INTEGER,
    book_title TEXT NOT NULL,
    book_synopsis TEXT,
    date_published DATE,
    author_id,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME,
    FOREIGN KEY (author_id) REFERENCES author_information(author_id),
    FOREIGN KEY (division_id) REFERENCES ddc_division(division_id)
);
CREATE TABLE images (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    image_path TEXT NOT NULL,
    book_id INTEGER NOT NULL,
    FOREIGN KEY (book_id) REFERENCES book_store(book_id)
);
CREATE TABLE author_information (
    author_id INTEGER PRIMARY KEY AUTOINCREMENT,
    author_name TEXT NOT NULL
);
CREATE TABLE ddc_class (
    class_id INTEGER PRIMARY KEY,
    class_label TEXT NOT NULL
);
CREATE TABLE ddc_division (
    division_id INTEGER PRIMARY KEY,
    class_id INTEGER NOT NULL,
    division_label TEXT NOT NULL
);
CREATE TABLE ddc_section (
    section_id INTEGER PRIMARY KEY,
    division_id INTEGER NOT NULL,
    section_code TEXT NOT NULL,
    section_label TEXT NOT NULL
);
"""


def _make_legacy_db(path):
    conn = sqlite3.connect(path)
    conn.executescript(LEGACY_SCHEMA)
    # Old wrong 200s labels: proves migration seeds corrected data, not these.
    conn.execute("INSERT INTO ddc_class VALUES (200, 'Religion')")
    conn.execute("INSERT INTO ddc_division VALUES (220, 200, 'Formerly Mormonism')")
    conn.execute("INSERT INTO author_information (author_name) VALUES ('Zash')")
    conn.execute(
        "INSERT INTO book_store "
        "(division_id, book_title, book_synopsis, date_published, author_id, "
        "created_at, updated_at) "
        "VALUES (510, 'Dune', 'Desert planet.', '1965-08-01', 1, "
        "'2026-06-07 15:50:47', NULL)"
    )
    # Invalid row: unknown division 9999 should be skipped with a warning.
    conn.execute(
        "INSERT INTO book_store "
        "(division_id, book_title, book_synopsis, date_published, author_id) "
        "VALUES (9999, 'Bad FK', NULL, 'not-a-date', 1)"
    )
    conn.execute("INSERT INTO images (image_path, book_id) VALUES ('covers/dune.jpg', 1)")
    conn.execute("INSERT INTO images (image_path, book_id) VALUES ('covers/orphan.jpg', 99)")
    conn.commit()
    conn.close()


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_migrate_legacy_db_copies_valid_rows_and_fixes_seed(tmp_path):
    legacy = tmp_path / "old.db"
    output = tmp_path / "new.db"
    _make_legacy_db(legacy)
    original_hash = _sha256(legacy)

    report = migrate_legacy_db(legacy, output)

    assert report.dewey_classes == 10
    assert report.dewey_divisions == 100
    assert report.authors_mapped == 1
    assert report.books_imported == 1
    assert report.images_imported == 1
    assert report.skipped == 2
    assert len(report.warnings) == 2
    # The original file must never be modified.
    assert _sha256(legacy) == original_hash

    engine = create_engine(f"sqlite:///{output.as_posix()}")
    with Session(engine) as db:
        author = db.scalar(select(Author))
        assert author is not None
        assert author.name == "Zash"

        book = db.scalar(select(Book))
        assert book is not None
        assert book.title == "Dune"
        assert book.synopsis == "Desert planet."
        assert book.date_published == date(1965, 8, 1)
        assert book.division_id == 510

        image = db.scalar(select(BookImage))
        assert image is not None
        assert image.image_path == "covers/dune.jpg"
        assert image.book_id == book.id

        division_220 = db.get(DeweyDivision, 220)
        assert division_220 is not None
        assert division_220.label == "The Bible"
        assert db.get(DeweyDivision, 290).label == "Other Religions"
    engine.dispose()


def test_migrate_refuses_overwrite_without_force_and_refuses_same_path(tmp_path):
    legacy = tmp_path / "old.db"
    output = tmp_path / "new.db"
    _make_legacy_db(legacy)

    with pytest.raises(ValueError):
        migrate_legacy_db(legacy, legacy)

    migrate_legacy_db(legacy, output)
    with pytest.raises(FileExistsError):
        migrate_legacy_db(legacy, output)

    # With force it replaces the output and still leaves the original alone.
    original_hash = _sha256(legacy)
    report = migrate_legacy_db(legacy, output, force=True)
    assert report.books_imported == 1
    assert _sha256(legacy) == original_hash


def test_migrate_missing_file_and_non_bookshelf_db(tmp_path):
    with pytest.raises(FileNotFoundError):
        migrate_legacy_db(tmp_path / "missing.db", tmp_path / "out.db")

    not_bookshelf = tmp_path / "random.db"
    sqlite3.connect(not_bookshelf).close()
    with pytest.raises(ValueError, match="legacy bookshelf DB"):
        migrate_legacy_db(not_bookshelf, tmp_path / "out.db")
