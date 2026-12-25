"""M5.3 local cover upload, serving, replacement, removal, and validation."""

from pathlib import Path

PNG = b"\x89PNG\r\n\x1a\n" + b"pretend-png-data"
JPEG = b"\xff\xd8\xff\xe0" + b"pretend-jpeg-data"
WEBP = b"RIFF\x10\x00\x00\x00WEBP" + b"pretend-webp-data"


def _upload(client, book_id: int, content: bytes, filename: str, mime: str, **params):
    return client.post(
        f"/api/books/{book_id}/cover",
        params=params,
        files={"file": (filename, content, mime)},
    )


def test_upload_serve_replace_and_delete_cover(client, make_book):
    book = make_book()
    uploaded = _upload(client, book["id"], PNG, "cover.png", "image/png")
    assert uploaded.status_code == 200, uploaded.text
    url = uploaded.json()["cover_url"]
    assert url.startswith("/api/covers/book-")
    assert url.endswith(".png")

    served = client.get(url)
    assert served.status_code == 200
    assert served.content == PNG
    assert served.headers["content-type"] == "image/png"
    assert "immutable" in served.headers["cache-control"]

    # Local cover path survives normal book edits (BookForm sends it back).
    patched = client.patch(f"/api/books/{book['id']}", json={"cover_url": url})
    assert patched.status_code == 200, patched.text
    assert patched.json()["cover_url"] == url

    # Replacing removes the previous local file.
    replaced = _upload(client, book["id"], JPEG, "cover.jpg", "image/jpeg")
    assert replaced.status_code == 200
    new_url = replaced.json()["cover_url"]
    assert new_url != url and new_url.endswith(".jpg")
    assert client.get(url).status_code == 404
    assert client.get(new_url).content == JPEG

    removed = client.delete(f"/api/books/{book['id']}/cover")
    assert removed.status_code == 200
    assert removed.json()["cover_url"] is None
    assert client.get(new_url).status_code == 404


def test_cover_upload_validates_size_type_and_safe_filenames(client, make_book):
    book = make_book()
    assert _upload(client, book["id"], b"not an image", "x.png", "image/png").status_code == 422
    assert _upload(client, book["id"], b"", "empty.png", "image/png").status_code == 422
    too_big = PNG + b"x" * (2 * 1024 * 1024)
    assert _upload(client, book["id"], too_big, "big.png", "image/png").status_code == 413
    assert _upload(client, book["id"], WEBP, "cover.webp", "image/webp").status_code == 200

    assert client.get("/api/covers/not-a-cover.txt").status_code == 404
    assert client.get("/api/covers/missing.png").status_code == 404
    # PATCH rejects traversal-like local cover paths.
    assert (
        client.patch(
            f"/api/books/{book['id']}", json={"cover_url": "/api/covers/../secret.png"}
        ).status_code
        == 422
    )


def test_upload_returns_selected_profile_reading(client, make_book):
    book = make_book()
    profile = client.post("/api/profiles", json={"name": "Alex"}).json()
    response = _upload(
        client,
        book["id"],
        PNG,
        "cover.png",
        "image/png",
        profile_id=profile["id"],
    )
    assert response.status_code == 200
    assert response.json()["cover_url"].startswith("/api/covers/")
    assert response.json()["reading"]["status"] == "want_to_read"


def test_cover_files_live_under_configured_directory(client, make_book):
    from app.config import settings

    book = make_book()
    response = _upload(client, book["id"], WEBP, "cover.webp", "image/webp")
    assert response.status_code == 200
    filename = response.json()["cover_url"].rsplit("/", 1)[-1]
    path = Path(settings.covers_dir) / filename
    assert path.is_file()
