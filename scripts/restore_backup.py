"""Restore a Bookshelf backup ZIP while the API server is stopped.

Usage (from the repo root):
    python scripts/restore_backup.py bookshelf-backup-YYYYMMDD-HHMMSS.zip
    python scripts/restore_backup.py backup.zip --database bookshelf.db \
        --covers-dir data/covers --force

Safety rules:
  * Archive format/paths are validated (manifest, SQLite integrity, generated
    cover filenames only; no extra/traversal entries).
  * Existing database/covers directory are refused unless --force is passed.
  * With --force, pre-restore copies are kept beside the target first.
  * Stop uvicorn before restoring so no live request writes to the old DB.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import zipfile
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

# Allow running this file directly (`python scripts/restore_backup.py`) without
# installing the package: make the repo root importable.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.backup import (  # noqa: E402
    BACKUP_FORMAT,
    COVERS_PREFIX,
    DATABASE_NAME,
    MANIFEST_NAME,
)
from app.covers import FILENAME_RE, MAX_COVER_BYTES  # noqa: E402

MAX_DATABASE_BYTES = 200 * 1024 * 1024
MAX_MANIFEST_BYTES = 1024 * 1024
REQUIRED_TABLES = {"books", "reading_entries", "alembic_version"}


@dataclass
class RestoreReport:
    database: str
    covers_dir: str
    books: int
    reading_entries: int
    covers_restored: int
    alembic_revision: str | None
    safety_backups: list[str]

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


def _validate_archive(archive_path: Path) -> tuple[dict[str, object], bytes, dict[str, bytes]]:
    if not archive_path.is_file():
        raise FileNotFoundError(f"Backup archive not found: {archive_path}")
    try:
        archive = zipfile.ZipFile(archive_path)
    except zipfile.BadZipFile as exc:
        raise ValueError("Backup file is not a valid ZIP archive.") from exc
    with archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("Backup archive contains duplicate entries.")
        allowed_manifest = {MANIFEST_NAME, DATABASE_NAME}
        for name in names:
            if name in allowed_manifest:
                continue
            if not name.startswith(COVERS_PREFIX):
                raise ValueError(f"Unexpected entry in backup archive: {name}")
            filename = name[len(COVERS_PREFIX) :]
            # Reject nested paths/traversal and non-generated filenames.
            if "/" in filename or "\\" in filename or not FILENAME_RE.fullmatch(filename):
                raise ValueError(f"Unsafe cover filename in backup archive: {name}")
        if MANIFEST_NAME not in names or DATABASE_NAME not in names:
            raise ValueError("Backup archive is missing manifest.json or bookshelf.db.")

        manifest_info = archive.getinfo(MANIFEST_NAME)
        if manifest_info.file_size > MAX_MANIFEST_BYTES:
            raise ValueError("Backup manifest is too large.")
        try:
            manifest = json.loads(archive.read(MANIFEST_NAME).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Backup manifest is not valid JSON.") from exc
        if not isinstance(manifest, dict) or manifest.get("format") != BACKUP_FORMAT:
            raise ValueError("Backup manifest has an unsupported format.")

        database_info = archive.getinfo(DATABASE_NAME)
        if database_info.file_size > MAX_DATABASE_BYTES:
            raise ValueError("Backup database is too large.")
        database_bytes = archive.read(DATABASE_NAME)

        covers: dict[str, bytes] = {}
        for name in names:
            if not name.startswith(COVERS_PREFIX):
                continue
            info = archive.getinfo(name)
            if info.file_size > MAX_COVER_BYTES:
                raise ValueError(f"Cover file is too large: {name}")
            covers[name[len(COVERS_PREFIX) :]] = archive.read(name)
        return manifest, database_bytes, covers


def _validate_database(temp_db: Path) -> tuple[int, int, str | None]:
    try:
        connection = sqlite3.connect(temp_db)
        try:
            check = connection.execute("PRAGMA integrity_check").fetchone()
            if check is None or check[0] != "ok":
                raise ValueError("Backup database failed SQLite integrity check.")
            tables = {
                row[0]
                for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
            }
            if not REQUIRED_TABLES <= tables:
                raise ValueError("Backup database is missing required tables.")
            books = int(connection.execute("SELECT COUNT(*) FROM books").fetchone()[0])
            reading_entries = int(
                connection.execute("SELECT COUNT(*) FROM reading_entries").fetchone()[0]
            )
            revision_row = connection.execute(
                "SELECT version_num FROM alembic_version LIMIT 1"
            ).fetchone()
        finally:
            connection.close()
    except sqlite3.DatabaseError as exc:
        raise ValueError("Backup database failed SQLite integrity check.") from exc
    return books, reading_entries, revision_row[0] if revision_row else None


def restore_backup(
    archive_path: Path,
    database_path: Path,
    covers_dir: Path,
    *,
    force: bool = False,
) -> RestoreReport:
    """Validate a backup and restore DB + covers to new paths, or with force."""
    manifest, database_bytes, covers = _validate_archive(Path(archive_path))
    database_path = Path(database_path)
    covers_dir = Path(covers_dir)
    if database_path.exists() and not force:
        raise FileExistsError(f"Database already exists: {database_path} (use --force to replace)")
    if covers_dir.exists() and any(covers_dir.iterdir()) and not force:
        raise FileExistsError(
            f"Covers directory is not empty: {covers_dir} (use --force to replace)"
        )

    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    safety_backups: list[str] = []
    database_path.parent.mkdir(parents=True, exist_ok=True)
    covers_dir.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="bookshelf-restore-", dir=database_path.parent) as tmp:
        temp_db = Path(tmp) / DATABASE_NAME
        temp_db.write_bytes(database_bytes)
        books, reading_entries, revision = _validate_database(temp_db)
        temp_covers = Path(tmp) / "covers"
        temp_covers.mkdir()
        for filename, content in covers.items():
            (temp_covers / filename).write_bytes(content)

        if database_path.exists():
            safety_db = database_path.with_name(f"{database_path.name}.pre-restore-{stamp}.bak")
            shutil.copy2(database_path, safety_db)
            safety_backups.append(str(safety_db))
        if covers_dir.exists() and any(covers_dir.iterdir()):
            safety_covers = covers_dir.with_name(f"{covers_dir.name}.pre-restore-{stamp}")
            shutil.copytree(covers_dir, safety_covers)
            safety_backups.append(str(safety_covers))

        os.replace(temp_db, database_path)
        if covers_dir.exists():
            shutil.rmtree(covers_dir)
        shutil.copytree(temp_covers, covers_dir)

    return RestoreReport(
        database=str(database_path),
        covers_dir=str(covers_dir),
        books=books,
        reading_entries=reading_entries,
        covers_restored=len(covers),
        alembic_revision=revision,
        safety_backups=safety_backups,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Restore a Bookshelf backup ZIP (stop the API server first)."
    )
    parser.add_argument("archive", type=Path, help="bookshelf-backup-*.zip")
    parser.add_argument(
        "--database",
        type=Path,
        default=Path("bookshelf.db"),
        help="target SQLite database path (default: bookshelf.db)",
    )
    parser.add_argument(
        "--covers-dir",
        type=Path,
        default=Path("data/covers"),
        help="target local covers directory (default: data/covers)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="replace existing database/covers after keeping pre-restore copies",
    )
    args = parser.parse_args(argv)
    try:
        report = restore_backup(
            args.archive,
            args.database,
            args.covers_dir,
            force=args.force,
        )
    except (FileNotFoundError, FileExistsError, ValueError, OSError) as exc:
        print(f"Restore failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report.as_dict(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
