# Senior-developer review — M1 backend industry refactor

- **Date:** 2026-12-21
- **Scope:** replace single-file `main.py` with `app/` package (FastAPI,
  SQLAlchemy models, Pydantic schemas, CRUD, routers, seed, config, database FK
  hook), legacy database migration script, pytest suite, tooling config,
  README/DEVELOPMENT/ARCHITECTURE/changelog updates.
- **Verdict:** **Approved.** All confirmed bugs from the HTML review are fixed
  and covered by tests; legacy data migration verified on a copy of the owner's
  real `bookshelf.db`.

## Findings / resolutions

| Area | Finding/risk | Resolution |
| --- | --- | --- |
| Write methods / routes | Original writes used GET and invalid `/add/{...}` path syntax; every handler named `root`. | REST routes under `/api/books`: POST create (201), GET read/list (200/404), PATCH partial (200/422), DELETE by id (204/404); handlers named for behavior. |
| Validation | No request validation; bad dates and unknown divisions were saved. | `BookCreate`/`BookUpdate` strip strings, enforce lengths/range/date; router returns 422 if division row missing; PATCH rejects explicit null for required fields and updates only sent fields. |
| Foreign keys | Declared but not enforced by SQLite; invalid division could be stored. | `PRAGMA foreign_keys = ON` connect hook in `app/database.py`; direct-SQL test confirms invalid insert raises `IntegrityError` and PRAGMA reads 1. |
| Data shape / correctness | Tuple rows; missing book returned 200 with `[]`; delete-by-title removed duplicates; 200s Dewey labels wrong; `updated_at` never set. | Nested Pydantic `BookRead` JSON with author/division; 404 on missing; delete by id + cascade image rows; corrected DDC 23 200s labels; `onupdate=func.now()` bumps `updated_at` (tested). |
| Connections/seeding | Tables created and Dewey seeded on every request; connection never closed. | Lifespan creates tables + seeds once; `get_db()` yields and closes session in `finally`; test confirms second startup does not duplicate Dewey rows. |
| CRUD boundaries | Business/SQL logic could leak into routers. | `crud.py` has no FastAPI imports; author find-or-create is case-insensitive and trims names; joinedload avoids N+1; LIKE wildcards escaped for literal search. |
| Legacy data | Industry schema uses new table names; owner's existing `bookshelf.db` holds personal library data (1 author `Zash`, 0 books) and wrong Dewey labels. | `scripts/migrate_legacy_db.py` opens old DB read-only, refuses same output path, refuses overwrite without `--force`, maps authors/books/images, skips invalid rows with warnings, seeds corrected Dewey; original file hash verified unchanged in tests and smoke check. |
| CORS / frontend readiness | Browser would block React dev server. | CORS allowlist from `CORS_ORIGINS` defaulting to Vite localhost ports; CORS preflight test passes. |
| Dependencies/tooling | No lint/format/test config; no docs for commands/env. | Added `requirements*.txt`, `pyproject.toml` (ruff/pytest), `.env.example`, README quick start, DEVELOPMENT env/migration/troubleshooting docs. |
| Owner voice | Refactor could erase the plain, grouped style. | Code comments/docstrings explain *why* in plain English; seed grouped by hundreds; formatting consistent via ruff; `docs/STYLE.md` documents style/voice. |

## Non-blocking notes

- FastAPI 0.168 emits a Starlette `TestClient` deprecation warning about future
  `httpx2` support in tests; harmless now, watch when upgrading test dependencies.
- Cover/image endpoints are not exposed yet; `crud.get_book_images` is ready for
  the M2.5 cover work and image deletion is tested via cascade.
- `BookRead` intentionally matches the explainer's base shape; ISBN, call
  number, location, and reading fields arrive in later milestones via Alembic.

## Verification evidence

Run from repo root with `venv` active (2026-12-21):

- `.\venv\Scripts\python.exe -m ruff check .` → **All checks passed!**
- `.\venv\Scripts\python.exe -m ruff format --check .` → **31 files already formatted**
- `.\venv\Scripts\python.exe -m pytest` → **21 passed, 1 warning** (testclient
  httpx deprecation notice only)
- Legacy migration smoke on a copy of actual `bookshelf.db` in temp:
  `Dewey classes seeded: 10`, `Dewey divisions seeded: 100`,
  `Authors mapped: 1`, `Books imported: 0`, `Images imported: 0`,
  `Rows skipped: 0`, `original_unchanged=True`; new DB has author `Zash`,
  220 = `The Bible`, 290 = `Other Religions`.
- Live uvicorn smoke (`DATABASE_URL` temp DB, port 8099): `/health` ok;
  `/api/dewey` 10 classes / 100 divisions; POST `/api/books` 201 with id 1,
  division `510 Mathematics`; GET by id + search working; missing book 404;
  DELETE 204 (not exposed as body) then GET 404.
- Tests cover: health, create/nested JSON, case-insensitive author reuse,
  unknown division 422 (range and DB), body validation, FK enforcement,
  get/404, search/filter/pagination, duplicate-title separation, partial PATCH,
  author PATCH, null/bad PATCH values, delete/cascade images, Dewey tree/200s,
  seed-once, authors endpoints, CORS, legacy migration valid/invalid rows,
  overwrite/force/same-path/missing/non-bookshelf errors.

## Remaining limits / next steps

- M2: migrate `frontend/` scaffold to strict TypeScript and build the real
  library UI; remove temporary `.git/info/exclude` entry for `frontend/`.
- Introduce Alembic before M2.5/M3 schema additions; add provider ADR for ISBN
  lookup and reading-data ADR for Goodreads replacement/CSV import.
- Configure GitHub `main` branch protection (require PR + CI) manually/when
  authenticated.
