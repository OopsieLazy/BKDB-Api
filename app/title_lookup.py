"""Reverse lookup: title + author -> candidate editions (ISBNs and covers).

Uses Open Library's public search endpoint first, then Google Books as a
fallback. Only fixed provider URLs are called, with the shared short-timeout,
User-Agent, redirect-allowlisted JSON client from isbn_lookup. Candidates are
returned for the user to choose; nothing is saved automatically.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import date
from typing import Any
from urllib.parse import urlencode

from app.isbn import normalize_isbn
from app.isbn_lookup import IsbnProviderError, get_json
from app.schemas import BookLookupCandidate

OPEN_LIBRARY_SEARCH_URL = "https://openlibrary.org/search.json"
GOOGLE_BOOKS_SEARCH_URL = "https://www.googleapis.com/books/v1/volumes"
JsonGetter = Callable[[str], dict[str, Any] | None]


def _text(value: Any, limit: int) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = " ".join(value.split())
    return cleaned[:limit] if cleaned else None


def _pages(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        pages = int(value)
    except (TypeError, ValueError):
        return None
    return pages if 1 <= pages <= 20000 else None


def _year_date(value: Any) -> date | None:
    if isinstance(value, bool):
        return None
    try:
        year = int(str(value)[:4])
    except (TypeError, ValueError):
        return None
    return date(year, 1, 1) if 1000 <= year <= 2100 else None


def _partial_date(value: Any) -> date | None:
    if not value:
        return None
    text = str(value).strip()
    match = re.match(r"^(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", text)
    if not match:
        year_match = re.search(r"\b(\d{4})\b", text)
        if not year_match:
            return None
        year = int(year_match.group(1))
        return date(year, 1, 1) if 1000 <= year <= 2100 else None
    year = int(match.group(1))
    if not 1000 <= year <= 2100:
        return None
    try:
        return date(year, int(match.group(2) or 1), int(match.group(3) or 1))
    except ValueError:
        return date(year, 1, 1)


def _pick_isbns(values: list[Any]) -> tuple[str | None, str | None]:
    """Return (isbn10, isbn13) from raw provider identifiers, preferring ISBN-13."""
    pairs = []
    for raw in values:
        if not isinstance(raw, str):
            continue
        try:
            pairs.append(normalize_isbn(raw))
        except ValueError:
            continue
    if not pairs:
        return None, None
    with_13 = next((pair for pair in pairs if pair.isbn13), pairs[0])
    isbn10 = next((pair.isbn10 for pair in pairs if pair.isbn10), with_13.isbn10)
    return isbn10, with_13.isbn13


def _https_cover(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    raw = value.strip()
    if raw.startswith("http://"):
        raw = "https://" + raw[len("http://") :]
    return raw if raw.startswith("https://") and len(raw) <= 500 else None


def _dedupe(candidates: list[BookLookupCandidate]) -> list[BookLookupCandidate]:
    seen: set[tuple[str, str]] = set()
    results: list[BookLookupCandidate] = []
    for candidate in candidates:
        key = (
            candidate.isbn_13
            or candidate.isbn_10
            or f"{candidate.title.lower()}|{candidate.author_name.lower()}",
            candidate.source,
        )
        if key in seen:
            continue
        seen.add(key)
        results.append(candidate)
        if len(results) >= 5:
            break
    return results


def lookup_open_library(
    title: str, author: str | None, get_json_fn: JsonGetter = get_json
) -> list[BookLookupCandidate]:
    fields = (
        "key,title,author_name,first_publish_year,isbn,cover_i,publisher,number_of_pages_median"
    )
    params: dict[str, str | int] = {
        "title": title,
        "limit": 5,
        "fields": fields,
    }
    if author:
        params["author"] = author
    url = f"{OPEN_LIBRARY_SEARCH_URL}?{urlencode(params)}"
    data = get_json_fn(url)
    if not data:
        return []
    docs = data.get("docs")
    if not isinstance(docs, list):
        return []
    candidates: list[BookLookupCandidate] = []
    for doc in docs[:5]:
        if not isinstance(doc, dict):
            continue
        book_title = _text(doc.get("title"), 300)
        if not book_title:
            continue
        authors = doc.get("author_name")
        author_name = "Unknown author"
        if isinstance(authors, list):
            for item in authors:
                cleaned = _text(item, 200)
                if cleaned:
                    author_name = cleaned
                    break
        isbns = doc.get("isbn")
        isbn_10, isbn_13 = _pick_isbns(isbns if isinstance(isbns, list) else [])
        cover_id = doc.get("cover_i")
        cover_url = None
        if isinstance(cover_id, int) and cover_id > 0:
            cover_url = f"https://covers.openlibrary.org/b/id/{cover_id}-L.jpg"
        publishers = doc.get("publisher")
        publisher = None
        if isinstance(publishers, list):
            for item in publishers:
                publisher = _text(item, 200)
                if publisher:
                    break
        candidates.append(
            BookLookupCandidate(
                title=book_title,
                author_name=author_name,
                date_published=_year_date(doc.get("first_publish_year")),
                publisher=publisher,
                page_count=_pages(doc.get("number_of_pages_median")),
                isbn_10=isbn_10,
                isbn_13=isbn_13,
                cover_url=cover_url,
                source="open_library",
            )
        )
    return _dedupe(candidates)


def lookup_google_books(
    title: str, author: str | None, get_json_fn: JsonGetter = get_json
) -> list[BookLookupCandidate]:
    query = f'intitle:"{title}"'
    if author:
        query += f' inauthor:"{author}"'
    url = f"{GOOGLE_BOOKS_SEARCH_URL}?{urlencode({'q': query, 'maxResults': 5})}"
    data = get_json_fn(url)
    if not data:
        return []
    items = data.get("items")
    if not isinstance(items, list):
        return []
    candidates: list[BookLookupCandidate] = []
    for item in items[:5]:
        if not isinstance(item, dict):
            continue
        info = item.get("volumeInfo")
        if not isinstance(info, dict):
            continue
        book_title = _text(info.get("title"), 300)
        if not book_title:
            continue
        author_name = "Unknown author"
        authors = info.get("authors")
        if isinstance(authors, list):
            for value in authors:
                cleaned = _text(value, 200)
                if cleaned:
                    author_name = cleaned
                    break
        identifiers = info.get("industryIdentifiers")
        raw_isbns: list[Any] = []
        if isinstance(identifiers, list):
            for identifier in identifiers:
                if isinstance(identifier, dict):
                    raw_isbns.append(identifier.get("identifier"))
        isbn_10, isbn_13 = _pick_isbns(raw_isbns)
        links = info.get("imageLinks")
        cover_url = None
        if isinstance(links, dict):
            cover_url = _https_cover(links.get("thumbnail") or links.get("smallThumbnail"))
        candidates.append(
            BookLookupCandidate(
                title=book_title,
                author_name=author_name,
                synopsis=_text(info.get("description"), 5000),
                date_published=_partial_date(info.get("publishedDate")),
                publisher=_text(info.get("publisher"), 200),
                page_count=_pages(info.get("pageCount")),
                isbn_10=isbn_10,
                isbn_13=isbn_13,
                cover_url=cover_url,
                source="google_books",
            )
        )
    return _dedupe(candidates)


def lookup_books_by_title_author(
    title: str, author: str | None = None, get_json_fn: JsonGetter = get_json
) -> list[BookLookupCandidate]:
    """Open Library search first, Google Books fallback; [] when neither matches.

    Raises IsbnProviderError only when every provider failed to answer.
    """
    clean_title = title.strip()
    clean_author = (author or "").strip() or None
    if not clean_title and not clean_author:
        return []
    if not clean_title:
        clean_title = clean_author or ""
    successes = 0
    last_error: IsbnProviderError | None = None
    for provider in (lookup_open_library, lookup_google_books):
        try:
            results = provider(clean_title, clean_author, get_json_fn)
        except IsbnProviderError as exc:
            last_error = exc
            continue
        successes += 1
        if results:
            return results
    if successes == 0 and last_error is not None:
        raise IsbnProviderError("Book lookup services are unavailable right now.") from last_error
    return []
