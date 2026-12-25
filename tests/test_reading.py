"""Reading tracker: default entries, status/rating/review updates, shelves, filters."""

from sqlalchemy import func, select

from app.database import SessionLocal
from app.models import ReadingEntry, Shelf


def test_new_book_gets_default_reading_entry(client, make_book):
    book = make_book()
    assert book["reading"] == {
        "status": "want_to_read",
        "rating": None,
        "review": None,
        "private_notes": None,
        "date_added": None,
        "date_started": None,
        "date_read": None,
        "current_page": None,
        "owned_copies": 1,
        "read_count": 0,
        "shelves": [],
        "updated_at": None,
    }


def test_patch_reading_status_rating_review_dates_shelves(client, make_book):
    book = make_book()
    response = client.patch(
        f"/api/books/{book['id']}/reading",
        json={
            "status": "read",
            "rating": 5,
            "review": "Loved it.",
            "private_notes": "Signed copy.",
            "date_added": "2026-01-02",
            "date_started": "2026-02-03",
            "date_read": "2026-03-04",
            "current_page": 316,
            "owned_copies": 2,
            "read_count": 2,
            "shelves": ["favorites", "YA Fiction", "favorites"],
        },
    )
    assert response.status_code == 200, response.text
    reading = response.json()["reading"]
    assert reading["status"] == "read"
    assert reading["rating"] == 5
    assert reading["review"] == "Loved it."
    assert reading["private_notes"] == "Signed copy."
    assert reading["date_added"] == "2026-01-02"
    assert reading["date_started"] == "2026-02-03"
    assert reading["date_read"] == "2026-03-04"
    assert reading["current_page"] == 316
    assert reading["owned_copies"] == 2
    assert reading["read_count"] == 2
    assert set(reading["shelves"]) == {"favorites", "YA Fiction"}
    assert reading["updated_at"] is not None

    # Updating only status preserves other fields and shelves.
    status_only = client.patch(
        f"/api/books/{book['id']}/reading", json={"status": "reading"}
    ).json()["reading"]
    assert status_only["status"] == "reading"
    assert status_only["rating"] == 5
    assert set(status_only["shelves"]) == {"favorites", "YA Fiction"}

    # Explicit nulls clear optional fields; shelves=[] clears shelves.
    cleared = client.patch(
        f"/api/books/{book['id']}/reading",
        json={
            "rating": None,
            "review": "  ",
            "private_notes": None,
            "date_read": None,
            "current_page": None,
            "shelves": [],
        },
    ).json()["reading"]
    assert cleared["rating"] is None
    assert cleared["review"] is None
    assert cleared["private_notes"] is None
    assert cleared["date_read"] is None
    assert cleared["current_page"] is None
    assert cleared["shelves"] == []


def test_shelves_are_reused_case_insensitively(client, make_book):
    first = make_book(title="First")
    second = make_book(title="Second")
    client.patch(f"/api/books/{first['id']}/reading", json={"shelves": ["Favorites"]})
    client.patch(f"/api/books/{second['id']}/reading", json={"shelves": ["favorites", "Book Club"]})
    with SessionLocal() as db:
        names = db.scalars(select(Shelf.name).order_by(Shelf.name)).all()
        assert names == ["Book Club", "Favorites"]
        assert db.scalar(select(func.count()).select_from(Shelf)) == 2


def test_reading_status_filter(client, make_book):
    read_book = make_book(title="Read Book")
    make_book(title="Open Book")
    client.patch(f"/api/books/{read_book['id']}/reading", json={"status": "read", "rating": 4})

    def titles(**params):
        return [b["title"] for b in client.get("/api/books", params=params).json()]

    assert titles(reading_status="read") == ["Read Book"]
    assert titles(reading_status="want_to_read") == ["Open Book"]
    assert titles(reading_status="reading") == []
    assert client.get("/api/books", params={"reading_status": "nope"}).status_code == 422


def test_reading_supports_on_hold_and_dropped_and_filters(client, make_book):
    paused = make_book(title="Paused Book")
    dropped = make_book(title="Dropped Book")
    finished = make_book(title="Finished Book")
    for book, status in [
        (paused, "on_hold"),
        (dropped, "dropped"),
        (finished, "read"),
    ]:
        response = client.patch(f"/api/books/{book['id']}/reading", json={"status": status})
        assert response.status_code == 200, response.text
        assert response.json()["reading"]["status"] == status

    def titles(**params):
        return [b["title"] for b in client.get("/api/books", params=params).json()]

    assert titles(reading_status="on_hold") == ["Paused Book"]
    assert titles(reading_status="dropped") == ["Dropped Book"]
    assert titles(reading_status="read") == ["Finished Book"]
    assert titles(reading_status="want_to_read") == []
    assert client.get("/api/books", params={"reading_status": "nope"}).status_code == 422


def test_reading_validation(client, make_book):
    book = make_book()
    url = f"/api/books/{book['id']}/reading"
    for payload in [
        {"status": "finished"},
        {"status": None},
        {"rating": 0},
        {"rating": 6},
        {"owned_copies": -1},
        {"owned_copies": None},
        {"read_count": -1},
        {"current_page": -1},
        {"shelves": ["x" * 41]},
        {"shelves": [f"tag {index}" for index in range(31)]},
        {"review": "x" * 50001},
    ]:
        assert client.patch(url, json=payload).status_code == 422, payload
    assert client.patch("/api/books/9999/reading", json={"status": "read"}).status_code == 404


def test_delete_book_cascades_reading_entry(client, make_book):
    book = make_book()
    client.patch(f"/api/books/{book['id']}/reading", json={"status": "read", "shelves": ["fav"]})
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(ReadingEntry)) == 1
    assert client.delete(f"/api/books/{book['id']}").status_code == 204
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(ReadingEntry)) == 0
