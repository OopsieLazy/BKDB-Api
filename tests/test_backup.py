"""M5.4 backup archive download and restore script safety/round-trip."""

import io
import json
import sqlite3
import zipfile

import pytest

from scripts.restore_backup import restore_backup

PNG = b"\x89PNG\r\n\x1a\n" + b"backup-cover-bytes"


def _make_backup(client, make_book):
    book = make_book(title="Backed Up", home_room="Study")
    assert client.patch(f"/api/books/{book['id']}", json={"tags": ["favorites"]}).status_code == 200
    uploaded = client.post(
        f"/api/books/{book['id']}/cover",
        files={"file": ("cover.png", PNG, "image/png")},
    )
    assert uploaded.status_code == 200
    response = client.get("/api/backup")
    assert response.status_code == 200, response.text
    return response


def test_backup_download_contains_snapshot_manifest_and_covers(client, make_book, tmp_path):
    response = _make_backup(client, make_book)
    assert response.headers["content-type"] == "application/zip"
    assert 'attachment; filename="bookshelf-backup-' in response.headers["content-disposition"]

    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        names = set(archive.namelist())
        manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
        assert manifest["format"] == "bookshelf-backup/1"
        assert manifest["alembic_revision"] == "0007_tags"
        assert manifest["counts"]["books"] == 1
        assert manifest["counts"]["reading_entries"] == 1
        assert manifest["counts"]["tags"] == 1
        cover_names = [name for name in names if name.startswith("covers/")]
        assert len(cover_names) == 1
        assert archive.read(cover_names[0]) == PNG

        snapshot_path = tmp_path / "snapshot.db"
        snapshot_path.write_bytes(archive.read("bookshelf.db"))
    connection = sqlite3.connect(snapshot_path)
    assert connection.execute("SELECT title, home_room FROM books").fetchall() == [
        ("Backed Up", "Study")
    ]
    assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    connection.close()


def test_restore_round_trips_and_force_keeps_safety_copies(client, make_book, tmp_path):
    response = _make_backup(client, make_book)
    archive_path = tmp_path / "backup.zip"
    archive_path.write_bytes(response.content)

    target_db = tmp_path / "restored" / "bookshelf.db"
    target_covers = tmp_path / "restored" / "covers"
    report = restore_backup(archive_path, target_db, target_covers)
    assert report.books == 1
    assert report.reading_entries == 1
    assert report.covers_restored == 1
    assert report.alembic_revision == "0007_tags"
    assert report.safety_backups == []

    connection = sqlite3.connect(target_db)
    assert connection.execute("SELECT title, home_room FROM books").fetchall() == [
        ("Backed Up", "Study")
    ]
    assert connection.execute("SELECT name FROM tags").fetchall() == [("favorites",)]
    connection.close()
    restored_covers = list(target_covers.iterdir())
    assert len(restored_covers) == 1
    assert restored_covers[0].read_bytes() == PNG

    with pytest.raises(FileExistsError):
        restore_backup(archive_path, target_db, target_covers)

    forced = restore_backup(archive_path, target_db, target_covers, force=True)
    assert len(forced.safety_backups) == 2
    assert all(path.exists() for path in map(__import__("pathlib").Path, forced.safety_backups))


def test_restore_rejects_unsafe_or_invalid_archives(tmp_path):
    archive_path = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("manifest.json", json.dumps({"format": "bookshelf-backup/1"}))
        archive.writestr("bookshelf.db", b"not sqlite")
        archive.writestr("covers/../evil.png", b"x")
    with pytest.raises(ValueError, match="Unsafe cover filename"):
        restore_backup(archive_path, tmp_path / "out.db", tmp_path / "out-covers")

    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("manifest.json", json.dumps({"format": "bookshelf-backup/1"}))
        archive.writestr("bookshelf.db", b"not sqlite")
    with pytest.raises(ValueError, match="integrity check"):
        restore_backup(archive_path, tmp_path / "out.db", tmp_path / "out-covers")

    empty_db = tmp_path / "empty.db"
    connection = sqlite3.connect(empty_db)
    connection.execute("CREATE TABLE unrelated (id INTEGER)")
    connection.commit()
    connection.close()
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("manifest.json", json.dumps({"format": "bookshelf-backup/1"}))
        archive.writestr("bookshelf.db", empty_db.read_bytes())
    with pytest.raises(ValueError, match="required tables"):
        restore_backup(archive_path, tmp_path / "out.db", tmp_path / "out-covers")
