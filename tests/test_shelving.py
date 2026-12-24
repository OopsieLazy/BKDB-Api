"""Strict Dewey numbers, library collections, and local shelf call numbers."""

import pytest


def _scythe_payload(**overrides):
    payload = {
        "title": "Scythe",
        "author_name": "Neal Shusterman",
        "division_id": 810,
        "dewey_number": "813.6",
        "collection": "YA Fiction",
        "call_number": "YA SHU",
        "synopsis": "Two teens are chosen to glean.",
    }
    payload.update(overrides)
    return payload


def test_create_and_read_shelving_fields_normalized(client):
    response = client.post(
        "/api/books",
        json=_scythe_payload(collection="  YA   Fiction  ", call_number=" ya   shu "),
    )
    assert response.status_code == 201, response.text
    book = response.json()
    assert book["title"] == "Scythe"
    assert book["division"]["code"] == "810"
    assert book["dewey_number"] == "813.6"
    assert book["collection"] == "YA Fiction"
    assert book["call_number"] == "YA SHU"

    # Another edition with a different local shelf code is a separate row.
    other = client.post(
        "/api/books",
        json=_scythe_payload(title="Thunderhead", collection="Fiction", call_number="fic shu"),
    ).json()
    assert other["call_number"] == "FIC SHU"
    assert other["collection"] == "Fiction"


def test_search_and_collection_filter(client):
    assert client.post("/api/books", json=_scythe_payload()).status_code == 201
    assert (
        client.post(
            "/api/books",
            json={
                "title": "The Joy of x",
                "author_name": "Steven Strogatz",
                "division_id": 510,
                "dewey_number": "510",
            },
        ).status_code
        == 201
    )

    def titles(**params):
        return [b["title"] for b in client.get("/api/books", params=params).json()]

    assert titles(search="813.6") == ["Scythe"]
    assert titles(search="YA SHU") == ["Scythe"]
    assert titles(search="YA Fiction") == ["Scythe"]
    assert titles(collection="ya fiction") == ["Scythe"]
    assert titles(collection="Fiction") == []
    assert titles(collection="Non-Fiction") == []
    assert sorted(titles(search="shusterman")) == ["Scythe"]


def test_patch_shelving_and_clear_fields(client):
    book = client.post("/api/books", json=_scythe_payload()).json()
    updated = client.patch(
        f"/api/books/{book['id']}",
        json={"collection": "Fiction", "call_number": "FIC SHU", "dewey_number": "813.6"},
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["collection"] == "Fiction"
    assert body["call_number"] == "FIC SHU"
    assert body["dewey_number"] == "813.6"

    # Column-only change of divisional relation works for matching numbers.
    moved = client.patch(
        f"/api/books/{book['id']}",
        json={"division_id": 810, "dewey_number": "810.9"},
    )
    assert moved.status_code == 200
    assert moved.json()["dewey_number"] == "810.9"

    cleared = client.patch(
        f"/api/books/{book['id']}",
        json={"dewey_number": None, "collection": None, "call_number": None},
    )
    assert cleared.status_code == 200
    body = cleared.json()
    assert body["dewey_number"] is None
    assert body["collection"] is None
    assert body["call_number"] is None


def test_invalid_dewey_number_is_rejected(client):
    base = {"title": "X", "author_name": "A", "division_id": 810}
    for bad in ["81.3", "813.", "abc", "8136", "813.6.1", "8.13", "813.6 "]:
        if bad == "813.6 ":
            # Outer whitespace is trimmed by the schema; this is valid.
            assert client.post("/api/books", json={**base, "dewey_number": bad}).status_code == 201
            continue
        assert client.post("/api/books", json={**base, "dewey_number": bad}).status_code == 422

    # 813.6 belongs to division 810, not 510 or 800.
    for division in (0, 510, 800, 820):
        r = client.post("/api/books", json=_scythe_payload(division_id=division))
        assert r.status_code == 422
        assert "must belong to division" in r.json()["detail"]


def test_patch_dewey_mismatch_and_validation(client):
    book = client.post("/api/books", json=_scythe_payload()).json()

    # Changing division without changing the DDC number is rejected.
    r = client.patch(f"/api/books/{book['id']}", json={"division_id": 510})
    assert r.status_code == 422
    assert "must belong" in r.json()["detail"]

    # Changing both together is accepted.
    r = client.patch(f"/api/books/{book['id']}", json={"division_id": 510, "dewey_number": "512.1"})
    assert r.status_code == 200
    assert r.json()["dewey_number"] == "512.1"

    assert (
        client.patch(f"/api/books/{book['id']}", json={"dewey_number": "51.2"}).status_code == 422
    )
    assert (
        client.patch(f"/api/books/{book['id']}", json={"call_number": "YA/SHU"}).status_code == 422
    )
    assert (
        client.patch(f"/api/books/{book['id']}", json={"collection": "x" * 81}).status_code == 422
    )


def test_shelving_blank_strings_become_null(client):
    book = client.post(
        "/api/books",
        json=_scythe_payload(dewey_number="   ", collection="  ", call_number="  "),
    ).json()
    assert book["dewey_number"] is None
    assert book["collection"] is None
    assert book["call_number"] is None


@pytest.mark.parametrize("bad_call", ["YA/SHU", "_YA", "YA @ SHU", "-YA"])
def test_invalid_call_number_rejected(client, bad_call):
    r = client.post("/api/books", json=_scythe_payload(call_number=bad_call))
    assert r.status_code == 422
