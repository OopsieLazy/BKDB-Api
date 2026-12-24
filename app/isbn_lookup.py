"""ISBN metadata lookup: Open Library first, Google Books as fallback.

Only fixed provider URLs are ever requested (never a URL supplied by the
browser). Requests are short-timeout, non-redirecting, and identified with a
User-Agent. Results are cached in SQLite by the router before returning.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import date
from typing import Any
from urllib.parse import quote, urljoin, urlparse

import httpx

from app.isbn import IsbnPair, normalize_isbn
from app.schemas import IsbnLookup

USER_AGENT = "Bookshelf/0.1 (personal local-first home library)"
OPEN_LIBRARY_ISBN_URL = "https://openlibrary.org/isbn/{isbn}.json"
OPEN_LIBRARY_AUTHOR_URL = "https://openlibrary.org{key}.json"
OPEN_LIBRARY_COVER_URL = "https://covers.openlibrary.org/b/id/{cover_id}-L.jpg"
GOOGLE_BOOKS_URL = "https://www.googleapis.com/books/v1/volumes?q=isbn:{isbn}&maxResults=1"
PROVIDER_HOSTS = {"openlibrary.org", "www.googleapis.com"}
JsonGetter = Callable[[str], dict[str, Any] | None]


class IsbnProviderError(Exception):
    """Raised when ISBN providers cannot be reached or return unusable data."""


def _safe_redirect_url(current_url: str, location: str | None) -> str:
    """Allow at most a same-provider HTTPS redirect (Open Library redirects ISBNs).

    This keeps fixed provider hosts only: a redirect to another site is refused
    rather than followed, so a provider quirk cannot turn into an SSRF vector.
    """
    if not location:
        raise IsbnProviderError("ISBN provider returned an empty redirect")
    target = urljoin(current_url, location)
    parsed = urlparse(target)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or host not in PROVIDER_HOSTS:
        raise IsbnProviderError("ISBN provider returned an unexpected redirect")
    return target


def _default_get_json(url: str) -> dict[str, Any] | None:
    current_url = url
    for _attempt in range(2):
        try:
            response = httpx.get(
                current_url,
                timeout=8.0,
                headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
                follow_redirects=False,
            )
        except httpx.HTTPError as exc:
            raise IsbnProviderError(f"Could not reach ISBN provider: {type(exc).__name__}") from exc
        if response.status_code in {301, 302, 303, 307, 308}:
            current_url = _safe_redirect_url(current_url, response.headers.get("location"))
            continue
        if response.status_code == 404:
            return None
        if response.status_code >= 400:
            raise IsbnProviderError(f"ISBN provider returned HTTP {response.status_code}")
        try:
            data = response.json()
        except ValueError as exc:
            raise IsbnProviderError("ISBN provider returned invalid JSON") from exc
        return data if isinstance(data, dict) else None
    raise IsbnProviderError("ISBN provider redirected too many times")


# Public alias for other provider modules (title/author lookup).
get_json = _default_get_json


def _parse_date(value: Any) -> date | None:
    """Best-effort date parsing for provider strings like '2012', '2012-10', or 'Oct 2012'."""
    if not value:
        return None
    text = str(value).strip()
    match = re.match(r"^(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", text)
    if match:
        year = int(match.group(1))
        month = int(match.group(2) or 1)
        day = int(match.group(3) or 1)
        try:
            return date(year, month, day)
        except ValueError:
            return date(year, 1, 1)
    year_match = re.search(r"\b(\d{4})\b", text)
    if year_match:
        return date(int(year_match.group(1)), 1, 1)
    return None


def _clean_text(value: Any, limit: int) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = " ".join(value.split()).strip()
    return cleaned[:limit] if cleaned else None


def _clean_pages(value: Any) -> int | None:
    try:
        pages = int(value)
    except (TypeError, ValueError):
        return None
    return pages if 1 <= pages <= 20000 else None


def _description_text(value: Any) -> str | None:
    if isinstance(value, dict):
        value = value.get("value")
    return _clean_text(value, 5000)


def _result(pair: IsbnPair, **fields: Any) -> IsbnLookup:
    return IsbnLookup(isbn_10=pair.isbn10, isbn_13=pair.isbn13, **fields)


def fetch_open_library(pair: IsbnPair, get_json: JsonGetter) -> IsbnLookup | None:
    """Look up one edition on Open Library; return None when the ISBN is unknown."""
    edition = get_json(OPEN_LIBRARY_ISBN_URL.format(isbn=pair.isbn13))
    if edition is None:
        return None
    title = _clean_text(edition.get("title"), 300)
    if not title:
        return None

    author_name: str | None = None
    authors = edition.get("authors")
    if isinstance(authors, list) and authors:
        first = authors[0]
        key = first.get("key") if isinstance(first, dict) else None
        if isinstance(key, str) and key.startswith("/authors/"):
            try:
                author_data = get_json(OPEN_LIBRARY_AUTHOR_URL.format(key=key))
            except IsbnProviderError:
                author_data = None
            if author_data:
                author_name = _clean_text(author_data.get("name"), 200)
    if not author_name:
        author_name = _clean_text(edition.get("by_statement"), 200) or "Unknown author"

    cover_url = None
    covers = edition.get("covers")
    if isinstance(covers, list):
        for cover_id in covers:
            if isinstance(cover_id, int) and cover_id > 0:
                cover_url = OPEN_LIBRARY_COVER_URL.format(cover_id=cover_id)
                break

    publishers = edition.get("publishers")
    publisher = None
    if isinstance(publishers, list):
        for item in publishers:
            publisher = _clean_text(item, 200)
            if publisher:
                break

    return _result(
        pair,
        title=title,
        author_name=author_name,
        synopsis=_description_text(edition.get("description")),
        date_published=_parse_date(edition.get("publish_date")),
        publisher=publisher,
        page_count=_clean_pages(edition.get("number_of_pages")),
        cover_url=cover_url,
        source="open_library",
    )


def fetch_google_books(pair: IsbnPair, get_json: JsonGetter) -> IsbnLookup | None:
    """Fallback provider: Google Books volumes search by ISBN-13."""
    url = GOOGLE_BOOKS_URL.format(isbn=quote(pair.isbn13))
    data = get_json(url)
    if not data:
        return None
    items = data.get("items")
    if not isinstance(items, list) or not items:
        return None
    volume = items[0] if isinstance(items[0], dict) else {}
    info = volume.get("volumeInfo") if isinstance(volume, dict) else None
    if not isinstance(info, dict):
        return None
    title = _clean_text(info.get("title"), 300)
    if not title:
        return None

    author_name = "Unknown author"
    authors = info.get("authors")
    if isinstance(authors, list):
        for item in authors:
            cleaned = _clean_text(item, 200)
            if cleaned:
                author_name = cleaned
                break

    cover_url = None
    links = info.get("imageLinks")
    if isinstance(links, dict):
        raw = links.get("thumbnail") or links.get("smallThumbnail")
        if isinstance(raw, str) and raw.startswith("http://"):
            raw = "https://" + raw[len("http://") :]
        if isinstance(raw, str) and raw.startswith("https://") and len(raw) <= 500:
            cover_url = raw

    return _result(
        pair,
        title=title,
        author_name=author_name,
        synopsis=_clean_text(info.get("description"), 5000),
        date_published=_parse_date(info.get("publishedDate")),
        publisher=_clean_text(info.get("publisher"), 200),
        page_count=_clean_pages(info.get("pageCount")),
        cover_url=cover_url,
        source="google_books",
    )


def lookup_isbn(raw_isbn: str, get_json: JsonGetter = _default_get_json) -> IsbnLookup | None:
    """Try Open Library, then Google Books; return None if neither knows the ISBN.

    Raises IsbnProviderError only when every attempted provider failed to answer.
    """
    pair = normalize_isbn(raw_isbn)
    successes = 0
    last_error: IsbnProviderError | None = None
    for provider in (fetch_open_library, fetch_google_books):
        try:
            result = provider(pair, get_json)
        except IsbnProviderError as exc:
            last_error = exc
            continue
        successes += 1
        if result is not None:
            return result
    if successes == 0 and last_error is not None:
        raise IsbnProviderError("ISBN lookup services are unavailable right now.") from last_error
    return None
