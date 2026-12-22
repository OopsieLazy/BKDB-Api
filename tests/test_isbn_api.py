"""ISBN lookup endpoint, cache behavior, and ISBN/cover fields on books."""

from datetime import date

from app.isbn_lookup import IsbnProviderError
from app.schemas import IsbnLookup

SAMPLE_LOOKUP = IsbnLookup(
    title="The Joy of x",
    author_name="Steven Strogatz",
    synopsis="A guided tour of math.",
    date_published=date(2012, 10, 2),
    publisher="Wiley",
    page_count=316,
    isbn_10="0306406152",
    isbn_13="9780306406157",
    cover_url="https://covers.openlibrary.org/b/id/12345-L.jpg",
    source="open_library",
)


def test_isbn_lookup_normalizes_returns_metadata_and_caches(client, monkeypatch):
    calls: list[str] = []

    def fake_lookup(isbn13: str):
        calls.append(isbn13)
        return SAMPLE_LOOKUP

    monkeypatch.setattr("app.routers.isbn.lookup_isbn", fake_lookup)

    response = client.get("/api/isbn/0-306-40615-2")
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "The Joy of x"
    assert body["author_name"] == "Steven Strogatz"
    assert body["isbn_13"] == "9780306406157"
    assert body["cover_url"] == "https://covers.openlibrary.org/b/id/12345-L.jpg"
    assert body["source"] == "open_library"
    assert calls == ["9780306406157"]

    # Same ISBN in 13-digit form gets the cached payload without another call.
    second = client.get("/api/isbn/9780306406157")
    assert second.status_code == 200
    assert second.json()["title"] == "The Joy of x"
    assert calls == ["9780306406157"]


def test_isbn_lookup_errors(client, monkeypatch):
    assert client.get("/api/isbn/not-an-isbn").status_code == 422

    monkeypatch.setattr("app.routers.isbn.lookup_isbn", lambda _isbn: None)
    missing = client.get("/api/isbn/9780306406157")
    assert missing.status_code == 404
    assert "No book found" in missing.json()["detail"]

    def unavailable(_isbn: str):
        raise IsbnProviderError("down")

    monkeypatch.setattr("app.routers.isbn.lookup_isbn", unavailable)
    failed = client.get("/api/isbn/9780306406157")
    assert failed.status_code == 502
    assert "unavailable" in failed.json()["detail"]


def test_book_create_stores_normalized_isbn_and_metadata_and_search_finds_it(client):
    response = client.post(
        "/api/books",
        json={
            "title": "The Joy of x",
            "author_name": "Steven Strogatz",
            "division_id": 510,
            "isbn": "0-306-40615-2",
            "publisher": "Wiley",
            "page_count": 316,
            "cover_url": "https://covers.openlibrary.org/b/id/12345-L.jpg",
        },
    )
    assert response.status_code == 201, response.text
    book = response.json()
    assert book["isbn_10"] == "0306406152"
    assert book["isbn_13"] == "9780306406157"
    assert book["publisher"] == "Wiley"
    assert book["page_count"] == 316
    assert book["cover_url"] == "https://covers.openlibrary.org/b/id/12345-L.jpg"

    by_isbn = client.get("/api/books", params={"search": "9780306406157"}).json()
    assert [item["id"] for item in by_isbn] == [book["id"]]

    # PATCH can replace or clear the ISBN.
    updated = client.patch(f"/api/books/{book['id']}", json={"isbn": "080442957X"}).json()
    assert updated["isbn_10"] == "080442957X"
    assert updated["isbn_13"] != "9780306406157"
    cleared = client.patch(f"/api/books/{book['id']}", json={"isbn": None}).json()
    assert cleared["isbn_10"] is None
    assert cleared["isbn_13"] is None


def test_book_validation_rejects_bad_isbn_cover_and_pages(client):
    base = {"title": "X", "author_name": "A", "division_id": 510}

    assert client.post("/api/books", json={**base, "isbn": "1234567890"}).status_code == 422
    assert (
        client.post("/api/books", json={**base, "cover_url": "javascript:alert(1)"}).status_code
        == 422
    )
    assert client.post("/api/books", json={**base, "page_count": 0}).status_code == 422
