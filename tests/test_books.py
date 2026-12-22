"""Book endpoints and database integrity tests.

Each function starting with test_ is one test. `assert X` means the test
fails if X is not true. Run them with: pytest
"""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal
from app.models import Book, BookImage


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


# --- POST -------------------------------------------------------------------


def test_create_book_returns_201_with_nested_data(client, make_book):
    book = make_book()
    assert book["id"] == 1
    assert book["author"]["name"] == "Steven Strogatz"
    assert book["division"] == {
        "id": 510,
        "label": "Mathematics",
        "class_id": 500,
        "code": "510",
    }
    assert book["date_published"] == "2012-10-02"
    assert book["created_at"] is not None
    assert book["updated_at"] is None


def test_create_book_reuses_existing_author_case_insensitive(client, make_book):
    first = make_book(title="Infinite Powers")
    second = make_book(title="Sync", author_name="  steven strogatz  ")
    assert first["author"]["id"] == second["author"]["id"]
    assert len(client.get("/api/authors").json()) == 1


def test_create_book_unknown_division_is_rejected(client):
    # 5 is inside the allowed 0-990 range, but isn't a real division
    # (real divisions go 0, 10, 20 ... 990).
    r = client.post("/api/books", json={"title": "X", "author_name": "A", "division_id": 5})
    assert r.status_code == 422
    assert "does not exist" in r.json()["detail"]
    # Out of range is caught even earlier, by the schema.
    assert (
        client.post(
            "/api/books",
            json={"title": "X", "author_name": "A", "division_id": 999},
        ).status_code
        == 422
    )


def test_create_book_validates_body(client):
    # Missing title.
    assert (
        client.post("/api/books", json={"author_name": "A", "division_id": 510}).status_code == 422
    )
    # Blank title (whitespace is stripped first).
    assert (
        client.post(
            "/api/books",
            json={"title": "   ", "author_name": "A", "division_id": 510},
        ).status_code
        == 422
    )
    # Bad date.
    r = client.post(
        "/api/books",
        json={
            "title": "T",
            "author_name": "A",
            "division_id": 510,
            "date_published": "not-a-date",
        },
    )
    assert r.status_code == 422
    # Division must be a number.
    assert (
        client.post(
            "/api/books",
            json={"title": "T", "author_name": "A", "division_id": "abc"},
        ).status_code
        == 422
    )


def test_database_rejects_unknown_division_even_without_api_validation(client, make_book):
    """SQLite foreign keys must be actually switched on, not just declared."""
    make_book()
    with SessionLocal() as db:
        assert db.execute(text("PRAGMA foreign_keys")).scalar() == 1
        db.add(Book(title="Bad FK", author_id=1, division_id=9999))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


# --- GET --------------------------------------------------------------------


def test_get_book_and_404(client, make_book):
    book = make_book()
    assert client.get(f"/api/books/{book['id']}").json()["title"] == "The Joy of x"
    r = client.get("/api/books/12345")
    assert r.status_code == 404
    assert r.json() == {"detail": "Book not found"}


def test_list_books_search_and_filters(client, make_book):
    make_book(title="The Joy of x")
    make_book(
        title="A Brief History of Time",
        author_name="Stephen Hawking",
        division_id=520,
    )
    make_book(
        title="The Origin of Species",
        author_name="Charles Darwin",
        division_id=570,
    )

    def titles(response):
        return [book["title"] for book in response.json()]

    assert titles(client.get("/api/books", params={"search": "joy"})) == ["The Joy of x"]
    assert titles(client.get("/api/books", params={"search": "hawk"})) == [
        "A Brief History of Time"
    ]
    assert titles(client.get("/api/books", params={"division_id": 570})) == [
        "The Origin of Species"
    ]
    assert len(client.get("/api/books", params={"limit": 2}).json()) == 2
    assert client.get("/api/books", params={"limit": 0}).status_code == 422


def test_same_title_books_are_separate(client, make_book):
    first = make_book(title="Poems", author_name="Author One")
    second = make_book(title="Poems", author_name="Author Two")
    client.delete(f"/api/books/{first['id']}")
    remaining = client.get("/api/books").json()
    assert [book["id"] for book in remaining] == [second["id"]]


# --- PATCH ------------------------------------------------------------------


def test_patch_updates_only_sent_fields(client, make_book):
    book = make_book()
    r = client.patch(f"/api/books/{book['id']}", json={"title": "The Joy of X (2nd ed.)"})
    assert r.status_code == 200
    updated = r.json()
    assert updated["title"] == "The Joy of X (2nd ed.)"
    assert updated["synopsis"] == book["synopsis"]
    assert updated["updated_at"] is not None


def test_patch_can_change_author(client, make_book):
    book = make_book()
    updated = client.patch(f"/api/books/{book['id']}", json={"author_name": "Someone Else"}).json()
    assert updated["author"]["name"] == "Someone Else"


def test_patch_rejects_null_title_and_bad_division(client, make_book):
    book = make_book()
    assert client.patch(f"/api/books/{book['id']}", json={"title": None}).status_code == 422
    assert client.patch(f"/api/books/{book['id']}", json={"division_id": 5}).status_code == 422
    assert client.patch("/api/books/999", json={"title": "x"}).status_code == 404


# --- DELETE -----------------------------------------------------------------


def test_delete_book_deletes_one_row_and_its_images(client, make_book):
    book = make_book()
    with SessionLocal() as db:
        db.add(BookImage(book_id=book["id"], image_path="covers/joy-of-x.jpg"))
        db.commit()

    r = client.delete(f"/api/books/{book['id']}")
    assert r.status_code == 204
    assert r.content == b""
    assert client.get(f"/api/books/{book['id']}").status_code == 404
    assert client.delete(f"/api/books/{book['id']}").status_code == 404

    with SessionLocal() as db:
        assert db.query(BookImage).count() == 0
