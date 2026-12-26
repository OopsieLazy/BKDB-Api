"""M5.5 Goodreads-compatible CSV export tests."""

import csv
import io

GOODREADS_COLUMNS = [
    "Book Id",
    "Title",
    "Author",
    "Additional Authors",
    "ISBN",
    "ISBN13",
    "My Rating",
    "Average Rating",
    "Publisher",
    "Binding",
    "Number of Pages",
    "Year Published",
    "Original Publication Year",
    "Date Read",
    "Date Added",
    "Bookshelves",
    "Bookshelves with positions",
    "Exclusive Shelf",
    "My Review",
    "Spoiler",
    "Private Notes",
    "Read Count",
    "Owned Copies",
]


def _make_scythe(client):
    book = client.post(
        "/api/books",
        json={
            "title": "Scythe",
            "author_name": "Neal Shusterman",
            "division_id": 810,
            "isbn": "9780306406157",
            "publisher": "Simon & Schuster",
            "page_count": 435,
            "date_published": "2016-11-22",
        },
    ).json()
    response = client.patch(
        f"/api/books/{book['id']}/reading",
        json={
            "status": "read",
            "rating": 4,
            "review": 'Loved it, "really".',
            "private_notes": "Signed copy",
            "date_added": "2019-12-01",
            "date_read": "2020-01-15",
            "owned_copies": 2,
            "read_count": 3,
            "shelves": ["ya-fiction", "favorites"],
        },
    )
    assert response.status_code == 200, response.text
    return book["id"]


def _parse_csv(response):
    raw = response.content
    assert raw.startswith(b"\xef\xbb\xbf")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    return reader.fieldnames, list(reader)


def test_export_writes_goodreads_columns_and_reading_fields(client):
    _make_scythe(client)
    other = client.post(
        "/api/books",
        json={"title": "Dune", "author_name": "Frank Herbert", "division_id": 810},
    ).json()
    assert other["id"]

    response = client.get("/api/export/goodreads")
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/csv")
    assert response.headers["x-content-type-options"] == "nosniff"
    disposition = response.headers["content-disposition"]
    assert disposition.startswith('attachment; filename="bookshelf-goodreads-')
    assert disposition.endswith('.csv"')

    columns, rows = _parse_csv(response)
    assert columns == GOODREADS_COLUMNS
    assert [row["Title"] for row in rows] == ["Dune", "Scythe"]

    dune, scythe = rows
    assert dune["Exclusive Shelf"] == "to-read"
    assert dune["My Rating"] == "0"
    assert dune["Read Count"] == "0"
    assert dune["Owned Copies"] == "1"
    assert dune["Bookshelves"] == ""

    assert scythe["Book Id"] == ""
    assert scythe["Author"] == "Neal Shusterman"
    assert scythe["ISBN"] == "0306406152"
    assert scythe["ISBN13"] == "9780306406157"
    assert scythe["My Rating"] == "4"
    assert scythe["Publisher"] == "Simon & Schuster"
    assert scythe["Number of Pages"] == "435"
    assert scythe["Year Published"] == "2016"
    assert scythe["Date Read"] == "2020/01/15"
    assert scythe["Date Added"] == "2019/12/01"
    assert scythe["Bookshelves"] == "favorites, ya-fiction"
    assert scythe["Bookshelves with positions"] == "favorites (#1), ya-fiction (#2)"
    assert scythe["Exclusive Shelf"] == "read"
    assert scythe["My Review"] == 'Loved it, "really".'
    assert scythe["Spoiler"] == "no"
    assert scythe["Private Notes"] == "Signed copy"
    assert scythe["Read Count"] == "3"
    assert scythe["Owned Copies"] == "2"


def test_export_maps_five_bookshelf_statuses_to_goodreads_shelves(client):
    statuses = ["want_to_read", "reading", "read", "on_hold", "dropped"]
    for index, status in enumerate(statuses):
        book = client.post(
            "/api/books",
            json={
                "title": f"Book {index}",
                "author_name": "Author",
                "division_id": 0,
            },
        ).json()
        patched = client.patch(f"/api/books/{book['id']}/reading", json={"status": status})
        assert patched.status_code == 200

    response = client.get("/api/export/goodreads")
    _, rows = _parse_csv(response)
    by_title = {row["Title"]: row["Exclusive Shelf"] for row in rows}
    assert by_title == {
        "Book 0": "to-read",
        "Book 1": "currently-reading",
        "Book 2": "read",
        "Book 3": "to-read",
        "Book 4": "to-read",
    }


def test_export_is_profile_scoped(client):
    book = client.post(
        "/api/books",
        json={"title": "Shared Book", "author_name": "Author", "division_id": 0},
    ).json()
    assert (
        client.patch(
            f"/api/books/{book['id']}/reading",
            json={"status": "read", "rating": 5, "shelves": ["owner-shelf"]},
        ).status_code
        == 200
    )
    profile = client.post("/api/profiles", json={"name": "Alex"})
    assert profile.status_code == 201, profile.text
    alex_id = profile.json()["id"]
    assert (
        client.patch(
            f"/api/books/{book['id']}/reading",
            params={"profile_id": alex_id},
            json={"status": "reading", "rating": 2, "shelves": ["alex-shelf"]},
        ).status_code
        == 200
    )

    owner_row = _parse_csv(client.get("/api/export/goodreads"))[1][0]
    assert owner_row["Exclusive Shelf"] == "read"
    assert owner_row["My Rating"] == "5"
    assert owner_row["Bookshelves"] == "owner-shelf"

    alex_row = _parse_csv(client.get("/api/export/goodreads", params={"profile_id": alex_id}))[1][0]
    assert alex_row["Exclusive Shelf"] == "currently-reading"
    assert alex_row["My Rating"] == "2"
    assert alex_row["Bookshelves"] == "alex-shelf"

    missing = client.get("/api/export/goodreads", params={"profile_id": 999})
    assert missing.status_code == 404


def test_export_round_trips_through_goodreads_import(client):
    _make_scythe(client)
    exported = client.get("/api/export/goodreads")
    assert exported.status_code == 200

    profile = client.post("/api/profiles", json={"name": "Reader"})
    assert profile.status_code == 201
    reader_id = profile.json()["id"]

    imported = client.post(
        "/api/import/goodreads",
        params={"dry_run": "false", "division_id": 0, "profile_id": reader_id},
        files={"file": ("export.csv", exported.content, "text/csv")},
    )
    assert imported.status_code == 200, imported.text
    report = imported.json()
    assert report["created_books"] == 0
    assert report["updated_books"] == 1
    assert report["skipped_rows"] == 0

    books = client.get("/api/books", params={"profile_id": reader_id}).json()
    assert len(books) == 1
    reading = books[0]["reading"]
    assert reading["status"] == "read"
    assert reading["rating"] == 4
    assert reading["review"] == 'Loved it, "really".'
    assert reading["private_notes"] == "Signed copy"
    assert reading["date_added"] == "2019-12-01"
    assert reading["date_read"] == "2020-01-15"
    assert reading["owned_copies"] == 2
    assert reading["read_count"] == 3
    assert set(reading["shelves"]) == {"favorites", "ya-fiction"}


def test_export_empty_library_is_header_only(client):
    response = client.get("/api/export/goodreads")
    assert response.status_code == 200
    columns, rows = _parse_csv(response)
    assert columns == GOODREADS_COLUMNS
    assert rows == []
