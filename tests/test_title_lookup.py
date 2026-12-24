"""Reverse title/author lookup: provider parsing, fallback, security, and API."""

from datetime import date

import pytest

from app.isbn_lookup import IsbnProviderError
from app.schemas import BookLookupCandidate
from app.title_lookup import _partial_date, lookup_books_by_title_author

SAMPLE_CANDIDATES = [
    BookLookupCandidate(
        title="Dune",
        author_name="Frank Herbert",
        synopsis="Desert planet.",
        date_published=date(1965, 8, 1),
        publisher="Chilton",
        page_count=412,
        isbn_10="0441172717",
        isbn_13="9780441172719",
        cover_url="https://covers.openlibrary.org/b/id/9-L.jpg",
        source="open_library",
    )
]


def test_open_library_search_parses_editions_and_prefers_isbn13():
    calls: list[str] = []

    def fake_get(url: str):
        calls.append(url)
        assert url.startswith("https://openlibrary.org/search.json?")
        assert "title=Dune" in url
        assert "author=Frank+Herbert" in url
        return {
            "docs": [
                {
                    "title": "Dune",
                    "author_name": ["Frank Herbert", "Other"],
                    "first_publish_year": 1965,
                    "isbn": ["0441172717", "978-0-441-17271-9", "bad"],
                    "cover_i": 9,
                    "publisher": ["Chilton"],
                    "number_of_pages_median": 412,
                },
                {
                    "title": "Dune",
                    "author_name": ["Frank Herbert"],
                    "first_publish_year": 1965,
                    "isbn": ["978-0-441-17271-9"],
                },
            ]
        }

    result = lookup_books_by_title_author("Dune", "Frank Herbert", fake_get)
    assert len(result) == 1  # duplicate ISBN-13 removed
    candidate = result[0]
    assert candidate.source == "open_library"
    assert candidate.title == "Dune"
    assert candidate.author_name == "Frank Herbert"
    assert candidate.isbn_13 == "9780441172719"
    assert candidate.isbn_10 == "0441172717"
    assert candidate.date_published == date(1965, 1, 1)
    assert candidate.publisher == "Chilton"
    assert candidate.page_count == 412
    assert candidate.cover_url == "https://covers.openlibrary.org/b/id/9-L.jpg"
    assert len(calls) == 1


def test_google_books_fallback_when_open_library_fails():
    calls: list[str] = []

    def fake_get(url: str):
        calls.append(url)
        if url.startswith("https://openlibrary.org/search.json"):
            raise IsbnProviderError("open library down")
        assert url.startswith("https://www.googleapis.com/books/v1/volumes?")
        return {
            "items": [
                {
                    "volumeInfo": {
                        "title": "Dune",
                        "authors": ["Frank Herbert"],
                        "description": "Desert planet.",
                        "publishedDate": "1965-08-01",
                        "publisher": "Chilton",
                        "pageCount": 412,
                        "industryIdentifiers": [
                            {"type": "ISBN_10", "identifier": "0441172717"},
                            {"type": "ISBN_13", "identifier": "9780441172719"},
                        ],
                        "imageLinks": {"thumbnail": "http://books.google.com/cover.jpg"},
                    }
                }
            ]
        }

    result = lookup_books_by_title_author("Dune", "Frank Herbert", fake_get)
    assert len(result) == 1
    candidate = result[0]
    assert candidate.source == "google_books"
    assert candidate.isbn_13 == "9780441172719"
    assert candidate.isbn_10 == "0441172717"
    assert candidate.date_published == date(1965, 8, 1)
    assert candidate.cover_url == "https://books.google.com/cover.jpg"
    assert len(calls) == 2


def test_partial_dates_reject_impossible_years_and_fall_back_to_jan_first():
    assert _partial_date("1965-08-01") == date(1965, 8, 1)
    assert _partial_date("1965-99-99") == date(1965, 1, 1)
    assert _partial_date("0000") is None
    assert _partial_date("not a date") is None
    assert _partial_date(None) is None


def test_unknown_title_returns_empty_and_all_failures_raise():
    def empty_get(_url: str):
        return {"docs": []} if "openlibrary" in _url else {"items": []}

    assert lookup_books_by_title_author("Not A Real Book", None, empty_get) == []

    def down_get(_url: str):
        raise IsbnProviderError("down")

    with pytest.raises(IsbnProviderError, match="unavailable"):
        lookup_books_by_title_author("Dune", "Frank Herbert", down_get)


def test_lookup_api_returns_candidates_and_validates(client, monkeypatch):
    received: list[tuple[str, str | None]] = []

    def fake_lookup(title: str, author: str | None = None):
        received.append((title, author))
        return SAMPLE_CANDIDATES

    monkeypatch.setattr("app.routers.lookup.lookup_books_by_title_author", fake_lookup)

    response = client.get("/api/lookup", params={"title": " Dune ", "author": "Frank Herbert"})
    assert response.status_code == 200
    body = response.json()
    assert body[0]["isbn_13"] == "9780441172719"
    assert body[0]["cover_url"] == "https://covers.openlibrary.org/b/id/9-L.jpg"
    assert received == [("Dune", "Frank Herbert")]

    assert client.get("/api/lookup", params={"title": "   "}).status_code == 422

    def unavailable(_title: str, _author: str | None = None):
        raise IsbnProviderError("down")

    monkeypatch.setattr("app.routers.lookup.lookup_books_by_title_author", unavailable)
    failed = client.get("/api/lookup", params={"title": "Dune"})
    assert failed.status_code == 502
    assert "unavailable" in failed.json()["detail"]
