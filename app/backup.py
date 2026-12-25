"""Consistent backup archive: SQLite snapshot + manifest + local cover files.

A backup is a ZIP with:
  manifest.json    format/version, timestamp, alembic revision, counts
  bookshelf.db     consistent SQLite snapshot made with sqlite3 backup API
  covers/<file>    validated generated local cover filenames only

Restore is intentionally a CLI script run while the server is stopped
(`scripts/restore_backup.py`), not an HTTP write, so a live database cannot be
replaced under active requests.
"""

from __future__ import annotations

import io
import json
import sqlite3
import tempfile
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy.engine import make_url

from app.config import settings
from app.covers import FILENAME_RE, LOCAL_COVER_RE

BACKUP_FORMAT = "bookshelf-backup/1"
MANIFEST_NAME = "manifest.json"
DATABASE_NAME = "bookshelf.db"
COVERS_PREFIX = "covers/"
COUNTED_TABLES = ("books", "authors", "profiles", "shelves", "reading_entries", "tags")


def _sqlite_database_path() -> Path:
    url = make_url(settings.database_url)
    if not url.drivername.startswith("sqlite") or not url.database or url.database == ":memory:":
        raise ValueError("Backups require a file-based SQLite DATABASE_URL.")
    path = Path(url.database)
    if not path.is_absolute():
        path = Path.cwd() / path
    return path


def _table_count(connection: sqlite3.Connection, table: str) -> int:
    exists = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table,),
    ).fetchone()
    if exists is None:
        return 0
    return int(connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])


def _backup_manifest(db_path: Path, covers: list[Path]) -> dict[str, Any]:
    connection = sqlite3.connect(db_path)
    try:
        revision_row = connection.execute(
            "SELECT version_num FROM alembic_version LIMIT 1"
        ).fetchone()
        counts = {table: _table_count(connection, table) for table in COUNTED_TABLES}
    finally:
        connection.close()
    return {
        "format": BACKUP_FORMAT,
        "created_at": datetime.now(UTC).isoformat(),
        "alembic_revision": revision_row[0] if revision_row else None,
        "counts": counts,
        "covers": [cover.name for cover in covers],
    }


def _local_covers(db_path: Path) -> list[Path]:
    """Only local covers referenced by a book (ignores orphan files)."""
    connection = sqlite3.connect(db_path)
    try:
        urls = [
            row[0]
            for row in connection.execute(
                "SELECT cover_url FROM books WHERE cover_url LIKE '/api/covers/%'"
            )
        ]
    finally:
        connection.close()
    directory = settings.covers_dir
    if not directory.is_dir():
        return []
    covers: list[Path] = []
    seen: set[str] = set()
    for url in sorted(urls):
        match = LOCAL_COVER_RE.fullmatch(url or "")
        if not match:
            continue
        filename = match.group(1)
        if filename in seen or not FILENAME_RE.fullmatch(filename):
            continue
        path = directory / filename
        if path.is_file():
            seen.add(filename)
            covers.append(path)
    return covers


def create_backup_bytes() -> tuple[bytes, str]:
    """Return (zip bytes, download filename) for a full local-instance backup."""
    db_path = _sqlite_database_path()
    if not db_path.is_file():
        raise FileNotFoundError("The SQLite database file does not exist yet.")
    with tempfile.TemporaryDirectory(prefix="bookshelf-backup-") as temp_dir:
        snapshot = Path(temp_dir) / DATABASE_NAME
        source = sqlite3.connect(db_path)
        target = sqlite3.connect(snapshot)
        try:
            source.backup(target)
        finally:
            target.close()
            source.close()
        covers = _local_covers(snapshot)
        manifest = _backup_manifest(snapshot, covers)
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(MANIFEST_NAME, json.dumps(manifest, indent=2, sort_keys=True))
            archive.write(snapshot, DATABASE_NAME)
            for cover in covers:
                archive.write(cover, f"{COVERS_PREFIX}{cover.name}")
    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    return buffer.getvalue(), f"bookshelf-backup-{timestamp}.zip"
