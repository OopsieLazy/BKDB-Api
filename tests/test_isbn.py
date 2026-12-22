"""ISBN normalization, provider parsing, fallback, and error behavior."""

from datetime import date

import pytest

from app.isbn import normalize_isbn
from app.isbn_lookup import IsbnProviderError, _default_get_json, lookup_isbn


def test_normalize_isbn10_and_13_round_trip():
    pair = normalize_isbn("0-306-40615-2")
    assert pair.isbn10 == "0306406152"
    assert pair.isbn13 == "9780306406157"
    assert normalize_isbn("9780306406157").isbn10 == "0306406152"

    x_pair = normalize_isbn("080442957X")
    assert x_pair.isbn10 == "080442957X"
    assert normalize_isbn(x_pair.isbn13).isbn10 == "080442957X"
    assert normalize_isbn('="978-0-306-40615-7"').isbn13 == "9780306406157"


def test_979_isbn13_has_no_isbn10():
    pair = normalize_isbn("9791032305690")
    assert pair.isbn13 == "9791032305690"
    assert pair.isbn10 is None


@pytest.mark.parametrize(
    "bad",
    ["", "1234567890", "9780306406158", "030640615", "978030640615X", "hello"],
)
def test_invalid_isbns_raise_value_error(bad):
    with pytest.raises(ValueError):
        normalize_isbn(bad)


def test_open_library_lookup_parses_metadata_and_author():
    calls: list[str] = []

    def fake_get(url: str):
        calls.append(url)
        if url == "https://openlibrary.org/isbn/9780306406157.json":
            return {
                "title": "The Joy of x",
                "authors": [{"key": "/authors/OL1A"}],
                "description": {"type": "text", "value": "A guided tour of math."},
                "publish_date": "2012",
                "publishers": ["Wiley"],
                "number_of_pages": 316,
                "covers": [12345],
            }
        if url == "https://openlibrary.org/authors/OL1A.json":
            return {"name": "Steven Strogatz"}
        return None

    result = lookup_isbn("0-306-40615-2", get_json=fake_get)
    assert result is not None
    assert result.source == "open_library"
    assert result.title == "The Joy of x"
    assert result.author_name == "Steven Strogatz"
    assert result.synopsis == "A guided tour of math."
    assert result.date_published == date(2012, 1, 1)
    assert result.publisher == "Wiley"
    assert result.page_count == 316
    assert result.isbn_10 == "0306406152"
    assert result.isbn_13 == "9780306406157"
    assert result.cover_url == "https://covers.openlibrary.org/b/id/12345-L.jpg"
    assert all("googleapis.com" not in url for url in calls)


def test_google_books_fallback_when_open_library_returns_none():
    seen: list[str] = []

    def fake_get(url: str):
        seen.append(url)
        if "googleapis.com" not in url:
            return None
        return {
            "items": [
                {
                    "volumeInfo": {
                        "title": "The Joy of x",
                        "authors": ["Steven Strogatz"],
                        "description": "A guided tour of math.",
                        "publishedDate": "2012-10-02",
                        "publisher": "Houghton Mifflin Harcourt",
                        "pageCount": 316,
                        "imageLinks": {"thumbnail": "http://books.google.com/cover.jpg"},
                    }
                }
            ]
        }

    result = lookup_isbn("9780306406157", get_json=fake_get)
    assert result is not None
    assert result.source == "google_books"
    assert result.date_published == date(2012, 10, 2)
    assert result.cover_url == "https://books.google.com/cover.jpg"
    assert result.author_name == "Steven Strogatz"
    assert len(seen) == 2


def test_provider_failure_falls_back_then_raises_when_all_fail():
    def open_library_down(url: str):
        if "googleapis.com" in url:
            return {"items": [{"volumeInfo": {"title": "Fallback", "authors": ["A"]}}]}
        raise IsbnProviderError("open library down")

    result = lookup_isbn("9780306406157", get_json=open_library_down)
    assert result is not None
    assert result.source == "google_books"
    assert result.title == "Fallback"

    def everything_down(url: str):
        raise IsbnProviderError("down")

    with pytest.raises(IsbnProviderError):
        lookup_isbn("9780306406157", get_json=everything_down)


def test_unknown_isbn_returns_none_not_error():
    assert lookup_isbn("9780306406157", get_json=lambda _url: None) is None


class _FakeResponse:
    def __init__(self, status_code: int, payload=None, location: str | None = None):
        self.status_code = status_code
        self._payload = payload
        self.headers = {"location": location} if location else {}

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


def test_http_get_follows_safe_provider_redirect(monkeypatch):
    calls: list[str] = []
    responses = [
        _FakeResponse(302, location="https://openlibrary.org/books/OL4256224M.json"),
        _FakeResponse(200, {"title": "The Joy of x"}),
    ]

    def fake_get(url: str, **_kwargs):
        calls.append(url)
        return responses.pop(0)

    monkeypatch.setattr("app.isbn_lookup.httpx.get", fake_get)
    assert _default_get_json("https://openlibrary.org/isbn/9780306406157.json") == {
        "title": "The Joy of x"
    }
    assert calls == [
        "https://openlibrary.org/isbn/9780306406157.json",
        "https://openlibrary.org/books/OL4256224M.json",
    ]


def test_http_get_refuses_redirect_to_another_host(monkeypatch):
    monkeypatch.setattr(
        "app.isbn_lookup.httpx.get",
        lambda *_args, **_kwargs: _FakeResponse(302, location="https://evil.example/data"),
    )
    with pytest.raises(IsbnProviderError, match="unexpected redirect"):
        _default_get_json("https://openlibrary.org/isbn/9780306406157.json")
