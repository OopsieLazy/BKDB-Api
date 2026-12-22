# Architecture

> **Status:** Current through M0 foundation and M1 backend refactor
> (2026-12-21). Features are tracked in [`ROADMAP.md`](ROADMAP.md).

## 1. What we are building

A local-first **home library database** and API organized around the Dewey
Decimal Classification, with a React frontend that grows into a personal
Goodreads replacement:

- Track every owned book with title, author, synopsis, publication date,
  Dewey division (and later full call number/section), ISBN, cover art, and
  home location/shelf.
- Track reading: read/not-read status, currently reading, want to read,
  ratings, reviews, shelves/tags, dates read, progress, and notes.
- Look up book metadata and covers by ISBN.
- Import a Goodreads library export (CSV) and keep it in sync without relying
  on the retired Goodreads public API.
- Stay local-first and private: SQLite file on hardware the owner controls; no
  telemetry, no required cloud services.

**Non-goals for the first versions:** social feeds, public profiles, paid
hosting, scraping third-party sites, or forcing an account/login for a local
single-user library.

## 2. System at a glance

```
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚ frontend/  React 19 + Vite    â”‚   (M2+)
â”‚ strict TypeScript, plain CSS  â”‚
â”‚ api module â†’ /api/*           â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
               â”‚ HTTP/JSON (dev proxy or same origin)
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â–¼â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚ backend: app/ (FastAPI)       â”‚
â”‚                               â”‚
â”‚ routers/  â†’ crud.py â†’ models  â”‚
â”‚    â†‘          â†‘               â”‚
â”‚ schemas.py  config/database   â”‚
â”‚                               â”‚
â”‚ ISBN lookup service (M2.5)    â”‚
â”‚  Open Library â†’ Google Books  â”‚
â”‚  cached in SQLite + covers    â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
               â”‚ SQLAlchemy 2 (SQLite, FK enforced per connection)
        â”Œâ”€â”€â”€â”€â”€â”€â–¼â”€â”€â”€â”€â”€â”€â”
        â”‚ bookshelf.dbâ”‚  (local, git-ignored)
        â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

## 3. Backend layers

Request flow for a write:

```
React form â†’ POST /api/books (JSON body)
  â†’ rÄuter/schemas: BookCreate validation (422 on bad input)
  â†’ router: checks Dewey division exists (422 if not)
  â†’ crud.create_book: find or create author, insert book, commit
  â†’ BookRead response: 201 Created with nested author + division
```

| Layer | File(s) | Responsibility |
| --- | --- | --- |
| Entry point | `app/main.py` | FastAPI app, lifespan startup (create tables + seed), CORS, router registration, `/health` |
| Settings | `app/config.py` | `DATABASE_URL`, `CORS_ORIGINS` from env/`.env` via pydantic-settings |
| Database plumbing | `app/database.py` | Engine, session factory, `get_db()` yield dependency, SQLite `PRAGMA foreign_keys = ON` connect hook, `Base` |
| Tables | `app/models.py` | `DeweyClass`, `DeweyDivision`, `DeweySection`, `Author`, `Book`, `BookImage` |
| Schemas | `app/schemas.py` | Input/output validation and JSON shapes (`BookCreate`, `BookUpdate`, `BookRead`, `AuthorRead`, `DeweyClassRead`, `DivisionRead`) |
| Database operations | `app/crud.py` | Pure DB logic, no HTTP: authors, Dewey tree, books; joined queries avoid N+1; pagination/search/filter; cascade delete images |
| Routers | `app/routers/books.py`, `authors.py`, `dewey.py` | HTTP endpoints, shared `get_book_or_404` dependency, status codes, error mapping |
| Seed | `app/seed.py` | Idempotent DDC 23 class/division labels (200s corrected) |
| Legacy import | `scripts/migrate_legacy_db.py` | One-time copy from old `book_store`/`author_information`/`ddc_*` schema into new tables; original file read-only |

### Design rules

- **Thin routers, reusable CRUD.** Business/SQL logic stays out of route
  handlers so it can be reused by scripts and future features.
- **Schemas at the edges.** A column added later does not leak into responses
  unless added to the output schema.
- **No raw tuples in responses.** Pydantic serializes nested objects with named
  keys.
- **Foreign keys are enforced.** Every SQLite connection runs
  `PRAGMA foreign_keys = ON`; bad `division_id` or `book_id` inserts are
  rejected by the database, not just hidden by joins.
- **Parameterized queries only.** SQLAlchemy/ORM or bound parameters; no string
  interpolation of user input.
- **Sessions close.** `get_db()` yields a session and closes it in `finally`,
  even when a request fails.
- **Startup once.** Tables and seed run once in the app lifespan, not on every
  request.
- **Sync route handlers.** `def` endpoints are fine for SQLite; FastAPI runs
  them in a thread pool.
- **CORS allowlist.** Only origins in `CORS_ORIGINS` (default localhost Vite
  ports) are allowed; configurable via environment.

## 4. Data model (M1 schema)

```
ddc_classes
  id            INTEGER PK      0, 100, 200 ... 900 (the DDC number itself)
  label         TEXT NOT NULL

ddc_divisions
  id            INTEGER PK      0, 10, 20 ... 990 (e.g. 510)
  class_id      INTEGER FK ddc_classes.id NOT NULL
  label         TEXT NOT NULL

ddc_sections
  id            INTEGER PK      (e.g. 516; table exists, not seeded yet)
  division_id   INTEGER FK ddc_divisions.id NOT NULL
  label         TEXT NOT NULL

authors
  id            INTEGER PK AUTOINCREMENT
  name          TEXT NOT NULL UNIQUE (indexed; CRUD reuse is case-insensitive)

books
  id            INTEGER PK AUTOINCREMENT
  title         TEXT NOT NULL (indexed)
  synopsis      TEXT NULL
  date_published DATE NULL
  author_id     INTEGER FK authors.id NOT NULL (indexed)
  division_id   INTEGER FK ddc_divisions.id NOT NULL (indexed)
  created_at    DATETIME NOT NULL (DB default)
  updated_at    DATETIME NULL (bumped on update)

book_images
  id            INTEGER PK AUTOINCREMENT
  book_id       INTEGER FK books.id ON DELETE CASCADE NOT NULL (indexed)
  image_path    TEXT NOT NULL (file path or URL, never image bytes in SQLite)
```

Planned additive fields (documented in ADRs when introduced):
`isbn_10`, `isbn_13` (normalized), `publisher`, `page_count`, `language`,
`cover_url`/local cover path, `dewey_number` full call number, `section_id`,
`location`/`shelf`; reading tables for accounts/profiles, reading status,
ratings, reviews, shelves/tags, dates; Goodreads source id for idempotent
import.

### Invariants

- **Dewey labels match DDC summaries**; 200s use divisions (210 Philosophy and
  Theory of Religion â€¦ 290 Other Religions), not the old 29x section labels.
- **Authors are reused case-insensitively** (trim whitespace; compare lower).
- **Books with the same title stay separate**; deletes/updates use `id`.
- **Deleting a book removes its image rows** (cascade + ORM relationship).
- **Legacy database is never modified** by migration; the script creates the
  target file.

## 5. Folder map

```
.
â”œâ”€â”€ app/
â”‚   â”œâ”€â”€ __init__.py
â”‚   â”œâ”€â”€ main.py          builds app: lifespan, CORS, routers, /health
â”‚   â”œâ”€â”€ config.py        settings from env/.env
â”‚   â”œâ”€â”€ database.py      engine, SessionLocal, get_db, FK hook, Base
â”‚   â”œâ”€â”€ models.py        SQLAlchemy tables
â”‚   â”œâ”€â”€ schemas.py       Pydantic request/response schemas
â”‚   â”œâ”€â”€ crud.py          database operations (no HTTP)
â”‚   â”œâ”€â”€ seed.py          Dewey classes/divisions seed (DDC 23 labels)
â”‚   â””â”€â”€ routers/
â”‚       â”œâ”€â”€ books.py     /api/books
â”‚       â”œâ”€â”€ authors.py   /api/authors
â”‚       â””â”€â”€ dewey.py     /api/dewey
â”œâ”€â”€ scripts/
â”‚   â””â”€â”€ migrate_legacy_db.py   one-time old bookshelf.db â†’ new schema
â”œâ”€â”€ tests/
â”‚   â”œâ”€â”€ conftest.py      fresh temp DB per test
â”‚   â”œâ”€â”€ test_books.py
â”‚   â”œâ”€â”€ test_dewey_and_authors.py
â”‚   â””â”€â”€ test_migration.py
â”œâ”€â”€ docs/                architecture, roadmap, style, development, ADRs, reviews
â”œâ”€â”€ frontend/            React + TypeScript app (M2+, scaffold preserved locally)
â”œâ”€â”€ DOCUMENTATION/       original owner notes/reference images
â”œâ”€â”€ .github/             CI workflow + PR template
â”œâ”€â”€ requirements.txt     runtime deps
â”œâ”€â”€ requirements-dev.txt runtime + pytest/httpx/ruff
â”œâ”€â”€ pyproject.toml       ruff + pytest config
â”œâ”€â”€ .env.example
â”œâ”€â”€ CONTRIBUTING.md
â”œâ”€â”€ CHANGELOG.md
â””â”€â”€ README.md
```

Local-only and git-ignored: `deepseek.md`, `AGENTS.md`, `opencode.jsonc`,
`.opencode/`, `docs/HANDOFF.md`, `docs/skills.md`, `Bookshelf API explained.html`,
`Research Papers/`, `venv/`, `*.db`, `.env`.

## 6. API surface (M1)

| Method | Path | Behavior | Success |
| --- | --- | --- | --- |
| GET | `/health` | Liveness | 200 `{"status":"ok"}` |
| GET | `/api/books?search=&author_id=&division_id=&skip=&limit=` | List/search books (title or author partial, any case) | 200 |
| POST | `/api/books` | Create book (JSON body) | 201 `BookRead` |
| GET | `/api/books/{book_id}` | One book | 200 / 404 |
| PATCH | `/api/books/{book_id}` | Partial update | 200 / 404 / 422 |
| DELETE | `/api/books/{book_id}` | Delete book + images | 204 / 404 |
| GET | `/api/authors` | All authors sorted by name | 200 |
| GET | `/api/authors/{author_id}` | One author | 200 / 404 |
| GET | `/api/dewey` | Classes nested with divisions (+ display `code`) | 200 |

## 7. Security and privacy posture

- **Local by default.** Server can bind loopback; SQLite file lives outside
  git. No secrets in repo; `.env` ignored.
- **Input validation at boundaries** via Pydantic schemas + DB constraints.
- **SQL injection resistant** via ORM/bound parameters.
- **External services (future ISBN lookup)** are server-side only, constructed
  from fixed provider URLs (never arbitrary user URLs), with timeouts, user
  agent, rate-limit-friendly caching, and source attribution. Cover images are
  stored as paths/URLs in `book_images`, never as blobs in SQLite.
- **Goodreads import (future)** validates CSV rows, limits upload size, is
  idempotent, and never executes imported text; reviews/notes are displayed
  escaped by React.
- **Accounts (future)** need an ADR before implementation. A local single-owner
  profile is the default; real auth only if the app is exposed beyond loopback.

## 8. External integrations research notes

- **Goodreads:** public API retired (no new keys; profile feed withdrawn);
  library **Export Library CSV** is the supported path for porting a library in
  2026. Format: Goodreads Book Id, Title, Author, Additional Authors, ISBN,
  ISBN13, My Rating, Average Rating, Publisher, Binding, Number of Pages, Year
  Published, Original Publication Year, Date Read, Date Added, Bookshelves,
  Bookshelves with positions, Exclusive Shelf, My Review, Spoiler, Private
  Notes, Read Count, Owned Copies.
- **ISBN metadata:** Open Library edition JSON (`/isbn/{isbn}.json`) and Covers
  API (`/b/isbn/{isbn}-L.jpg` or cover ID; ~100 requests/IP per 5 min when
  keyed by ISBN; identify app with `User-Agent`); Google Books fallback
  (`/books/v1/volumes?q=isbn:{isbn}`; no key needed initially, quotas apply).
  Validate ISBN-10/13 checksums and normalize to ISBN-13.
- **Dewey Decimal Classification:** DDC is maintained/licensed by OCLC; use
  public summary class/division labels with attribution and avoid copying
  proprietary full schedules. Record chosen labels and source in an ADR when
  extending seed data.

## 9. Verification and change discipline

- Backend gate: `ruff check .`, `ruff format --check .`, `pytest` (fresh temp
  DB per test; migration, FK, validation, CORS, seed-once tests).
- Frontend gate (from M2): lint, strict typecheck, Vitest/RTL, production build.
- Every PR uses the template, updates roadmap/changelog/docs, and adds a dated
  senior review note in `docs/reviews/`.
