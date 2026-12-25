"""M5.2 shared library tags: CRUD via books, search/filter, validation, migration."""

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def _payload(**overrides):
    payload = {
        "title": "Scythe",
        "author_name": "Neal Shusterman",
        "division_id": 810,
    }
    payload.update(overrides)
    return payload


def test_tags_create_normalize_patch_search_filter_and_profile_shared(client):
    created = client.post(
        "/api/books",
        json=_payload(tags=[" Favorites ", "favorites", "Signed  Copy", " "]),
    )
    assert created.status_code == 201, created.text
    book = created.json()
    assert book["tags"] == ["Favorites", "Signed Copy"]

    other = client.post(
        "/api/books",
        json=_payload(title="Dune", author_name="Frank Herbert", tags=["sci-fi", "Favorites"]),
    ).json()
    assert other["tags"] == ["Favorites", "sci-fi"]

    tags = client.get("/api/tags")
    assert tags.status_code == 200
    assert [tag["name"] for tag in tags.json()] == ["Favorites", "sci-fi", "Signed Copy"]

    def titles(**params):
        return [b["title"] for b in client.get("/api/books", params=params).json()]

    assert sorted(titles(tag="favorites")) == ["Dune", "Scythe"]
    assert titles(tag=" SCI-FI ") == ["Dune"]
    assert titles(tag="missing") == []
    assert titles(search="signed") == ["Scythe"]
    assert sorted(titles(search="favorites")) == ["Dune", "Scythe"]

    # Tags are shared catalogue metadata: another profile sees the same tags.
    profile = client.post("/api/profiles", json={"name": "Alex"}).json()
    shared = client.get(f"/api/books/{book['id']}", params={"profile_id": profile["id"]}).json()
    assert shared["tags"] == ["Favorites", "Signed Copy"]

    updated = client.patch(
        f"/api/books/{book['id']}",
        json={"tags": ["signed copy", "science fiction"]},
    )
    assert updated.status_code == 200
    # Existing tag spelling is reused case-insensitively.
    assert updated.json()["tags"] == ["science fiction", "Signed Copy"]
    assert [tag["name"] for tag in client.get("/api/tags").json()] == [
        "Favorites",
        "sci-fi",
        "science fiction",
        "Signed Copy",
    ]

    cleared = client.patch(f"/api/books/{book['id']}", json={"tags": []})
    assert cleared.status_code == 200
    assert cleared.json()["tags"] == []
    assert client.patch(f"/api/books/{book['id']}", json={"tags": None}).json()["tags"] == []

    # Deleting a book removes its tag links (unused tags no longer listed).
    assert client.delete(f"/api/books/{other['id']}").status_code == 204
    assert [tag["name"] for tag in client.get("/api/tags").json()] == []


def test_tags_validation(client):
    assert client.post("/api/books", json=_payload(tags=["x" * 41])).status_code == 422
    assert (
        client.post(
            "/api/books", json=_payload(tags=[f"tag {index}" for index in range(31)])
        ).status_code
        == 422
    )
    assert client.post("/api/books", json=_payload(tags="not-a-list")).status_code == 422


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


def test_tags_migration_preserves_books_and_adds_tables(tmp_path):
    db_path = tmp_path / "tags_upgrade.db"
    _alembic(db_path, "upgrade", "0006_home_location")
    con = sqlite3.connect(db_path)
    con.execute(
        "INSERT INTO books (id, title, author_id, division_id) VALUES (1, 'Existing', 1, 510)"
    )
    con.commit()
    con.close()

    _alembic(db_path, "upgrade", "0007_tags")
    con = sqlite3.connect(db_path)
    assert con.execute("SELECT title FROM books").fetchall() == [("Existing",)]
    assert con.execute("SELECT version_num FROM alembic_version").fetchone() == ("0007_tags",)
    tables = {row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"tags", "book_tags"} <= tables
    con.execute("INSERT INTO tags (id, name) VALUES (1, 'favorites')")
    con.execute("INSERT INTO book_tags (book_id, tag_id) VALUES (1, 1)")
    con.commit()
    con.close()
