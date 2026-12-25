"""M5.1 home location fields and migration 0006."""

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def _book_payload(**overrides):
    payload = {
        "title": "Scythe",
        "author_name": "Neal Shusterman",
        "division_id": 810,
    }
    payload.update(overrides)
    return payload


def test_home_location_create_read_patch_clear_and_search(client):
    created = client.post(
        "/api/books",
        json=_book_payload(
            home_room="  Living   Room ",
            home_shelf="Shelf 2",
            home_box=" Box   A ",
        ),
    )
    assert created.status_code == 201, created.text
    book = created.json()
    assert book["home_room"] == "Living Room"
    assert book["home_shelf"] == "Shelf 2"
    assert book["home_box"] == "Box A"

    plain = client.post(
        "/api/books", json=_book_payload(title="No Location", author_name="Someone")
    ).json()
    assert plain["home_room"] is None
    assert plain["home_shelf"] is None
    assert plain["home_box"] is None

    assert [b["title"] for b in client.get("/api/books", params={"search": "living"}).json()] == [
        "Scythe"
    ]
    assert [b["title"] for b in client.get("/api/books", params={"search": "box a"}).json()] == [
        "Scythe"
    ]
    assert [b["title"] for b in client.get("/api/books", params={"search": "shelf 2"}).json()] == [
        "Scythe"
    ]

    patched = client.patch(
        f"/api/books/{book['id']}",
        json={"home_room": "Study", "home_shelf": "  ", "home_box": None},
    )
    assert patched.status_code == 200
    assert patched.json()["home_room"] == "Study"
    assert patched.json()["home_shelf"] is None
    assert patched.json()["home_box"] is None

    cleared = client.patch(
        f"/api/books/{book['id']}",
        json={"home_room": None, "home_shelf": None, "home_box": None},
    )
    assert cleared.status_code == 200
    assert cleared.json()["home_room"] is None
    assert cleared.json()["home_shelf"] is None
    assert cleared.json()["home_box"] is None


def test_home_location_validation(client):
    for field in ("home_room", "home_shelf", "home_box"):
        response = client.post("/api/books", json=_book_payload(**{field: "x" * 81}))
        assert response.status_code == 422, field
        assert field in response.text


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


def test_home_location_migration_preserves_books(tmp_path):
    db_path = tmp_path / "location_upgrade.db"
    _alembic(db_path, "upgrade", "0005_reading_statuses")
    con = sqlite3.connect(db_path)
    con.execute(
        "INSERT INTO books (id, title, author_id, division_id) VALUES (1, 'Existing', 1, 510)"
    )
    con.commit()
    con.close()

    _alembic(db_path, "upgrade", "0006_home_location")
    con = sqlite3.connect(db_path)
    assert con.execute("SELECT title FROM books").fetchall() == [("Existing",)]
    assert con.execute("SELECT version_num FROM alembic_version").fetchone() == (
        "0006_home_location",
    )
    columns = {row[1] for row in con.execute("PRAGMA table_info('books')")}
    assert {"home_room", "home_shelf", "home_box"} <= columns
    con.close()
