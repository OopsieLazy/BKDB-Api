"""Goodreads Export Library CSV preview/import tests."""

import pytest

HEADER = (
    "Book Id,Title,Author,Additional Authors,ISBN,ISBN13,My Rating,Average Rating,"
    "Publisher,Binding,Number of Pages,Year Published,Original Publication Year,"
    "Date Read,Date Added,Bookshelves,Bookshelves with positions,Exclusive Shelf,"
    "My Review,Spoiler,Private Notes,Read Count,Owned Copies"
)


def _csv(*rows: str) -> bytes:
    return ("\ufeff" + HEADER + "\n" + "\n".join(rows) + "\n").encode("utf-8")


GOODREADS_CSV = _csv(
    "123,Scythe,Neal Shusterman,,0306406152,9780306406157,4,4.2,Simon & Schuster,"
    'Hardcover,435,2016,2016,2020/01/15,2019/12/01,"ya-fiction, favorites",'
    'ya-fiction (#1),read,"Loved it",no,"Signed copy",1,1',
    '124,A Brief History of Time,Stephen Hawking,,,,"0",4.0,Bantam,Paperback,256,'
    "1988,1988,,2020/02/01,science,,currently-reading,,no,,0,",
    '125,,Missing Author,,,,"0",0,,,0,,, , ,,,,to-read,,no,,0,0',
)


def _post_import(client, content: bytes = GOODREADS_CSV, **params):
    query = "&".join(f"{key}={value}" for key, value in params.items())
    url = "/api/import/goodreads" + (f"?{query}" if query else "")
    return client.post(
        url,
        files={"file": ("goodreads_library_export.csv", content, "text/csv")},
    )


def test_preview_is_default_and_does_not_write(client):
    response = _post_import(client, division_id=810)
    assert response.status_code == 200, response.text
    report = response.json()
    assert report["dry_run"] is True
    assert report["total_rows"] == 3
    assert report["valid_rows"] == 2
    assert report["skipped_rows"] == 1
    assert report["created_books"] == 0
    assert report["updated_books"] == 0
    assert report["errors"] == [{"row": 4, "message": "Title is required."}]
    assert client.get("/api/books").json() == []


def test_import_creates_books_reading_entries_and_shelves(client):
    response = _post_import(client, dry_run="false", division_id=810, collection="YA%20Fiction")
    assert response.status_code == 200, response.text
    report = response.json()
    assert report["dry_run"] is False
    assert report["total_rows"] == 3
    assert report["valid_rows"] == 2
    assert report["created_books"] == 2
    assert report["updated_books"] == 0
    assert report["skipped_rows"] == 1
    assert report["errors"][0]["row"] == 4

    books = client.get("/api/books").json()
    assert [b["title"] for b in books] == ["A Brief History of Time", "Scythe"]

    scythe = next(b for b in books if b["title"] == "Scythe")
    assert scythe["goodreads_book_id"] == 123
    assert scythe["isbn_10"] == "0306406152"
    assert scythe["isbn_13"] == "9780306406157"
    assert scythe["publisher"] == "Simon & Schuster"
    assert scythe["page_count"] == 435
    assert scythe["date_published"] == "2016-01-01"
    assert scythe["division"]["code"] == "810"
    assert scythe["collection"] == "YA Fiction"
    reading = scythe["reading"]
    assert reading["status"] == "read"
    assert reading["rating"] == 4
    assert reading["review"] == "Loved it"
    assert reading["private_notes"] == "Signed copy"
    assert reading["date_added"] == "2019-12-01"
    assert reading["date_read"] == "2020-01-15"
    assert reading["owned_copies"] == 1
    assert reading["read_count"] == 1
    assert set(reading["shelves"]) == {"favorites", "ya-fiction"}

    brief = next(b for b in books if b["title"] == "A Brief History of Time")
    assert brief["reading"]["status"] == "reading"
    assert brief["reading"]["rating"] is None
    assert brief["reading"]["owned_copies"] == 1
    assert brief["reading"]["read_count"] == 0
    assert brief["reading"]["shelves"] == ["science"]
    assert brief["isbn_13"] is None


def test_reimport_is_idempotent_and_updates_reading_data(client):
    first = _post_import(client, dry_run="false", division_id=810)
    assert first.json()["created_books"] == 2

    updated_csv = _csv(
        "123,Scythe,Neal Shusterman,,0306406152,9780306406157,5,4.2,Simon & Schuster,"
        'Hardcover,435,2016,2016,2020/02/20,2019/12/01,"ya-fiction, favorites",'
        'ya-fiction (#1),read,"Even better on reread",no,"Signed copy",1,2',
        '124,A Brief History of Time,Stephen Hawking,,,,"0",4.0,Bantam,Paperback,256,'
        "1988,1988,,2020/02/01,science,,currently-reading,,no,,0,",
    )
    second = _post_import(client, updated_csv, dry_run="false", division_id=510)
    assert second.status_code == 200
    report = second.json()
    assert report["created_books"] == 0
    assert report["updated_books"] == 2
    books = client.get("/api/books").json()
    assert len(books) == 2
    scythe = next(b for b in books if b["title"] == "Scythe")
    assert scythe["reading"]["rating"] == 5
    assert scythe["reading"]["review"] == "Even better on reread"
    assert scythe["reading"]["date_read"] == "2020-02-20"
    assert scythe["reading"]["owned_copies"] == 2
    # Existing division/collection are preserved on update.
    assert scythe["division"]["code"] == "810"


def test_import_matches_existing_book_by_isbn_without_duplicate(client):
    created = client.post(
        "/api/books",
        json={
            "title": "Manual Title",
            "author_name": "Neal Shusterman",
            "division_id": 810,
            "isbn": "9780306406157",
        },
    ).json()
    response = _post_import(client, dry_run="false", division_id=810)
    assert response.json()["updated_books"] == 1
    assert response.json()["created_books"] == 1
    books = client.get("/api/books").json()
    assert len(books) == 2
    assert any(b["id"] == created["id"] and b["title"] == "Manual Title" for b in books)
    matched = next(b for b in books if b["id"] == created["id"])
    assert matched["reading"]["status"] == "read"
    assert matched["reading"]["rating"] == 4


def test_import_rejects_bad_csv_bad_division_and_oversized_file(client):
    bad_header = client.post(
        "/api/import/goodreads",
        files={"file": ("bad.csv", b"Name,Writer\nX,Y\n", "text/csv")},
    )
    assert bad_header.status_code == 422
    assert "Title and Author" in bad_header.json()["detail"]

    not_csv = client.post(
        "/api/import/goodreads",
        files={"file": ("bad.csv", b"\xff\xfe\x00", "text/csv")},
    )
    assert not_csv.status_code == 422

    division = _post_import(client, dry_run="false", division_id=5)
    assert division.status_code == 422
    assert "does not exist" in division.json()["detail"]

    big = _post_import(client, b"x" * (5 * 1024 * 1024 + 1), dry_run="true")
    assert big.status_code == 413


def test_import_warns_for_bad_optional_values(client):
    csv_bytes = _csv(
        "200,Odd Row,Some Author,,not-an-isbn,,9,0,,,,not-a-year,,bad-date,bad-date,"
        '"read, , favorites",,read,,no,,many,',
    )
    preview = _post_import(client, csv_bytes, division_id=0)
    assert preview.status_code == 200
    report = preview.json()
    assert report["valid_rows"] == 1
    assert report["warnings"]
    assert any("ISBN" in w["message"] for w in report["warnings"])
    assert any("rating" in w["message"] for w in report["warnings"])
    assert any("Date" in w["message"] for w in report["warnings"])

    imported = _post_import(client, csv_bytes, dry_run="false", division_id=0)
    assert imported.status_code == 200
    book = client.get("/api/books").json()[0]
    assert book["reading"]["status"] == "read"
    assert book["reading"]["rating"] is None
    assert book["reading"]["date_added"] is None
    assert book["reading"]["owned_copies"] == 1
    assert book["reading"]["read_count"] == 0
    assert book["reading"]["shelves"] == ["favorites"]


@pytest.mark.parametrize("bad_row", ["126,,Author", "127,Title,"])
def test_import_skips_rows_missing_required_fields(client, bad_row):
    response = _post_import(client, _csv(bad_row), dry_run="true", division_id=0)
    assert response.json()["valid_rows"] == 0
    assert response.json()["skipped_rows"] == 1
