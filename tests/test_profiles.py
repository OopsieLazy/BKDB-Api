"""M4 local profiles: CRUD, per-profile reading/shelves, import scope, delete cascade."""

from sqlalchemy import func, select

from app.database import SessionLocal
from app.models import Profile, ReadingEntry, Shelf, reading_entry_shelves

CSV_HEADER = (
    "Book Id,Title,Author,ISBN,ISBN13,My Rating,Publisher,Number of Pages,"
    "Year Published,Date Read,Date Added,Bookshelves,Exclusive Shelf,"
    "My Review,Private Notes,Read Count,Owned Copies"
)


def _goodreads_csv() -> bytes:
    row = (
        "123,Scythe,Neal Shusterman,,9780306406157,5,Simon & Schuster,435,"
        '2016,2020/01/15,2019/12/01,"favorites, ya",read,"Loved it",'
        '"Signed copy",1,1'
    )
    return ("\ufeff" + CSV_HEADER + "\n" + row + "\n").encode("utf-8")


def _create_profile(client, name: str = "Alex"):
    response = client.post("/api/profiles", json={"name": name})
    assert response.status_code == 201, response.text
    return response.json()


def test_profiles_crud_validation_and_default_protection(client):
    listed = client.get("/api/profiles")
    assert listed.status_code == 200
    assert listed.json() == [
        {
            "id": 1,
            "name": "Owner",
            "created_at": listed.json()[0]["created_at"],
            "is_default": True,
        }
    ]

    created = client.post("/api/profiles", json={"name": "  Alex   Reader "})
    assert created.status_code == 201, created.text
    alex = created.json()
    assert alex["id"] == 2
    assert alex["name"] == "Alex Reader"
    assert alex["is_default"] is False

    assert client.post("/api/profiles", json={"name": "alex reader"}).status_code == 422
    assert client.post("/api/profiles", json={"name": "   "}).status_code == 422
    assert client.post("/api/profiles", json={"name": "x" * 81}).status_code == 422

    renamed = client.patch("/api/profiles/2", json={"name": "Sam"})
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Sam"
    assert client.patch("/api/profiles/2", json={"name": "owner"}).status_code == 422
    assert client.patch("/api/profiles/999", json={"name": "Ghost"}).status_code == 404

    # The default profile can be renamed but not deleted.
    default_renamed = client.patch("/api/profiles/1", json={"name": "Household"})
    assert default_renamed.status_code == 200
    assert default_renamed.json()["is_default"] is True
    forbidden = client.delete("/api/profiles/1")
    assert forbidden.status_code == 409
    assert "default profile" in forbidden.json()["detail"]
    assert client.delete("/api/profiles/999").status_code == 404

    assert client.delete("/api/profiles/2").status_code == 204
    assert [profile["id"] for profile in client.get("/api/profiles").json()] == [1]


def test_reading_and_shelves_are_isolated_per_profile(client, make_book):
    first = make_book(title="First")
    second = make_book(title="Second")
    alex = _create_profile(client, "Alex")

    # Profile creation backfills default reading entries for existing books.
    for book in (first, second):
        response = client.get(f"/api/books/{book['id']}", params={"profile_id": alex["id"]})
        assert response.status_code == 200
        assert response.json()["reading"]["status"] == "want_to_read"

    alex_book = client.patch(
        f"/api/books/{first['id']}/reading",
        params={"profile_id": alex["id"]},
        json={"status": "read", "rating": 5, "shelves": ["favorites"]},
    )
    assert alex_book.status_code == 200
    assert alex_book.json()["reading"]["status"] == "read"
    assert alex_book.json()["reading"]["rating"] == 5
    assert alex_book.json()["reading"]["shelves"] == ["favorites"]

    # Owner still sees default state; same shelf name is separate per profile.
    owner_book = client.patch(
        f"/api/books/{first['id']}/reading",
        json={"status": "reading", "shelves": ["favorites"]},
    )
    assert owner_book.status_code == 200
    assert owner_book.json()["reading"]["status"] == "reading"
    assert owner_book.json()["reading"]["rating"] is None

    owner_list = client.get("/api/books").json()
    alex_list = client.get("/api/books", params={"profile_id": alex["id"]}).json()
    assert {book["title"]: book["reading"]["status"] for book in owner_list} == {
        "First": "reading",
        "Second": "want_to_read",
    }
    assert {book["title"]: book["reading"]["status"] for book in alex_list} == {
        "First": "read",
        "Second": "want_to_read",
    }

    assert [
        book["title"]
        for book in client.get(
            "/api/books", params={"profile_id": alex["id"], "reading_status": "read"}
        ).json()
    ] == ["First"]
    assert client.get("/api/books", params={"reading_status": "read"}).json() == []

    # New books get default entries for every existing profile.
    third = make_book(title="Third")
    assert (
        client.get(f"/api/books/{third['id']}", params={"profile_id": alex["id"]}).json()[
            "reading"
        ]["status"]
        == "want_to_read"
    )

    with SessionLocal() as db:
        shelves = db.scalars(
            select(Shelf).where(Shelf.name == "favorites").order_by(Shelf.profile_id)
        ).all()
        assert [shelf.profile_id for shelf in shelves] == [1, alex["id"]]
        assert db.scalar(select(func.count()).select_from(ReadingEntry)) == 6

    # Invalid or unknown profile ids are rejected consistently.
    assert client.get("/api/books", params={"profile_id": 999}).status_code == 404
    assert client.get(f"/api/books/{first['id']}", params={"profile_id": 999}).status_code == 404
    assert (
        client.patch(
            f"/api/books/{first['id']}/reading",
            params={"profile_id": 999},
            json={"status": "read"},
        ).status_code
        == 404
    )
    assert client.get("/api/books", params={"profile_id": 0}).status_code == 422


def test_goodreads_import_targets_one_profile(client):
    alex = _create_profile(client, "Alex")
    response = client.post(
        "/api/import/goodreads",
        params={
            "dry_run": "false",
            "division_id": 810,
            "profile_id": alex["id"],
        },
        files={"file": ("goodreads.csv", _goodreads_csv(), "text/csv")},
    )
    assert response.status_code == 200, response.text
    assert response.json()["created_books"] == 1

    alex_book = client.get("/api/books", params={"profile_id": alex["id"]}).json()[0]
    assert alex_book["reading"]["status"] == "read"
    assert alex_book["reading"]["rating"] == 5
    assert set(alex_book["reading"]["shelves"]) == {"favorites", "ya"}

    owner_book = client.get("/api/books").json()[0]
    assert owner_book["reading"]["status"] == "want_to_read"
    assert owner_book["reading"]["shelves"] == []

    preview = client.post(
        "/api/import/goodreads",
        params={"division_id": 810, "profile_id": alex["id"]},
        files={"file": ("goodreads.csv", _goodreads_csv(), "text/csv")},
    )
    assert preview.status_code == 200
    assert preview.json()["dry_run"] is True

    missing = client.post(
        "/api/import/goodreads",
        params={"division_id": 810, "profile_id": 999},
        files={"file": ("goodreads.csv", _goodreads_csv(), "text/csv")},
    )
    assert missing.status_code == 404


def test_deleting_profile_removes_only_its_reading_data(client, make_book):
    book = make_book(title="Shared Book")
    alex = _create_profile(client, "Alex")
    client.patch(
        f"/api/books/{book['id']}/reading",
        json={"status": "read", "shelves": ["favorites"]},
    )
    client.patch(
        f"/api/books/{book['id']}/reading",
        params={"profile_id": alex["id"]},
        json={"status": "read", "rating": 4, "shelves": ["favorites"]},
    )

    assert client.delete(f"/api/profiles/{alex['id']}").status_code == 204

    owner_book = client.get(f"/api/books/{book['id']}").json()
    assert owner_book["reading"]["status"] == "read"
    assert owner_book["reading"]["shelves"] == ["favorites"]
    assert client.get("/api/books", params={"profile_id": alex["id"]}).status_code == 404

    with SessionLocal() as db:
        assert db.get(Profile, alex["id"]) is None
        assert db.scalars(select(Profile.id)).all() == [1]
        assert db.scalars(select(Shelf.profile_id)).all() == [1]
        assert db.scalars(select(ReadingEntry.profile_id)).all() == [1]
        assert db.scalar(select(func.count()).select_from(reading_entry_shelves)) == 1
        assert db.scalar(select(func.count()).select_from(ReadingEntry)) == 1
