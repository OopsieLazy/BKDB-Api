"""0005_reading_statuses upgrade keeps existing rows and allows new statuses."""

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def _alembic(db_path: Path, *args: str) -> None:
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"
    subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=REPO_ROOT,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )


def test_reading_status_migration_preserves_rows_and_adds_statuses(tmp_path):
    db_path = tmp_path / "upgrade.db"
    _alembic(db_path, "upgrade", "0004_reading_tracker")

    con = sqlite3.connect(db_path)
    # 0004 already creates the default Owner profile (id 1).
    con.execute(
        "INSERT INTO books (id, title, author_id, division_id) VALUES (1, 'Existing', 1, 510)"
    )
    con.execute(
        "INSERT INTO reading_entries (profile_id, book_id, status, owned_copies, read_count) "
        "VALUES (1, 1, 'read', 1, 0)"
    )
    con.commit()
    con.close()

    _alembic(db_path, "upgrade", "0005_reading_statuses")

    con = sqlite3.connect(db_path)
    rows = con.execute("SELECT book_id, status FROM reading_entries").fetchall()
    assert rows == [(1, "read")]
    assert con.execute("SELECT version_num FROM alembic_version").fetchone() == (
        "0005_reading_statuses",
    )

    con.execute(
        "INSERT INTO books (id, title, author_id, division_id) VALUES (2, 'Paused', 1, 510)"
    )
    con.execute(
        "INSERT INTO reading_entries (profile_id, book_id, status, owned_copies, read_count) "
        "VALUES (1, 2, 'on_hold', 1, 0)"
    )
    con.execute(
        "INSERT INTO reading_entries (profile_id, book_id, status, owned_copies, read_count) "
        "VALUES (1, 3, 'dropped', 1, 0)"
    )
    assert con.execute("SELECT status FROM reading_entries ORDER BY id").fetchall() == [
        ("read",),
        ("on_hold",),
        ("dropped",),
    ]
    try:
        con.execute(
            "INSERT INTO reading_entries (profile_id, book_id, status, owned_copies, read_count) "
            "VALUES (1, 4, 'finished', 1, 0)"
        )
        raise AssertionError("unknown status should violate the check constraint")
    except sqlite3.IntegrityError:
        pass
    con.close()
