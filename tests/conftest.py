"""Shared test setup: a fresh temporary SQLite database for every test.

pytest loads this file automatically. "Fixtures" are functions a test asks for
by parameter name, e.g. `def test_health(client)`. Every test gets an empty
database in a temp folder, so tests never touch the owner's bookshelf.db.
"""

import os
import tempfile
from pathlib import Path

# This must happen BEFORE importing the app: config.py reads DATABASE_URL at
# import time and builds the engine from it.
_TMP_DIR = tempfile.mkdtemp(prefix="bookshelf-tests-")
_DB_PATH = Path(_TMP_DIR) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_DB_PATH.as_posix()}"
os.environ["COVERS_DIR"] = str(Path(_TMP_DIR) / "covers")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    """A fake browser that calls the API directly without a real server."""
    # Wipe every table (plus Alembic's version table), then `with TestClient`
    # runs startup migrations and seed against a fresh schema.
    with engine.begin() as connection:
        Base.metadata.drop_all(bind=connection)
        connection.exec_driver_sql("DROP TABLE IF EXISTS alembic_version")
    covers_dir = Path(os.environ["COVERS_DIR"])
    if covers_dir.exists():
        import shutil

        shutil.rmtree(covers_dir)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def make_book(client):
    """Helper that POSTs a valid book; override only the fields you care about."""

    def _make(**overrides):
        body = {
            "title": "The Joy of x",
            "synopsis": "A guided tour of math.",
            "date_published": "2012-10-02",
            "author_name": "Steven Strogatz",
            "division_id": 510,
        }
        body.update(overrides)
        response = client.post("/api/books", json=body)
        assert response.status_code == 201, response.text
        return response.json()

    return _make
