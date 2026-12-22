"""Dewey seed data, author endpoints, and CORS tests."""


def test_dewey_tree_is_seeded(client):
    classes = client.get("/api/dewey").json()
    assert [c["code"] for c in classes] == [
        "000",
        "100",
        "200",
        "300",
        "400",
        "500",
        "600",
        "700",
        "800",
        "900",
    ]
    assert all(len(c["divisions"]) == 10 for c in classes)
    # Every division sits under the right class.
    for c in classes:
        assert all(d["id"] // 100 * 100 == c["id"] for d in c["divisions"])


def test_200s_use_division_labels(client):
    religion = client.get("/api/dewey").json()[2]
    labels = {d["code"]: d["label"] for d in religion["divisions"]}
    assert labels["220"] == "The Bible"
    assert labels["290"] == "Other Religions"


def test_seed_runs_only_once(client):
    # A second startup against the same DB must not duplicate rows.
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as second:
        assert len(second.get("/api/dewey").json()) == 10


def test_authors_endpoints(client, make_book):
    book = make_book(author_name="Ursula K. Le Guin")
    authors = client.get("/api/authors").json()
    assert authors == [{"id": book["author"]["id"], "name": "Ursula K. Le Guin"}]
    assert client.get(f"/api/authors/{book['author']['id']}").status_code == 200
    assert client.get("/api/authors/999").status_code == 404


def test_cors_allows_vite_dev_server(client):
    r = client.options(
        "/api/books",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"
