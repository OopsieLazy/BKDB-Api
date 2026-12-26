# Architecture

> **Status:** Current through **M3 reading tracker + Goodreads CSV import**
> (2026-12-23), on top of M2.7 shelving, M2.6 routed pages, M2.5 ISBN
> lookup/covers, M2 frontend, M1 backend, and M0 foundation. Features are
> tracked in [`ROADMAP.md`](ROADMAP.md). Key decisions are in
> [`decisions/`](decisions/) (ADR 0001 architecture, ADR 0002 frontend,
> ADR 0003 ISBN lookup/covers, ADR 0004 History API routing, ADR 0005
> shelving/call numbers, ADR 0006 reading tracker/Goodreads import).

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
┌──────────────────────────────────────────────┐
│ frontend/  React 19 + Vite + strict TS       │
│ plain CSS tokens, accessible components      │
│ api.ts → /api/* (Vite dev proxy in dev)      │
└───────────────────────┬──────────────────────┘
                        │ HTTP/JSON
┌───────────────────────▼──────────────────────┐
│ backend: app/ (FastAPI)                      │
│                                              │
│ routers/ → crud.py → models.py               │
│    ↑          ↑                              │
│ schemas.py  config.py / database.py          │
│                                              │
│ ISBN lookup service (M2.5)                   │
│  Open Library → Google Books, cached SQLite  │
│ Alembic migrations (0001 baseline, 0002 ISBN) │
└───────────────────────┬──────────────────────┘
                        │ SQLAlchemy 2 (SQLite, FK enforced per connection)
                 ┌──────▼───────┐
                 │ bookshelf.db │  (local, git-ignored)
                 └──────────────┘
```

## 3. Components

### 3.1 Frontend (`frontend/`)

| Item | Value |
| --- | --- |
| Stack | React 19, Vite 8, strict TypeScript, plain CSS custom-property tokens |
| Tests | Vitest + Testing Library + jsdom (8 files, 63 tests; Node 22.22.2+) |
| Lint | oxlint (clean, zero warnings) |
| Build (M5.5) | 83.74 KB gzip JS (`index-xqQk0CBq.js`), 6.81 KB gzip CSS (`index-B3Gkwbdg.css`), 0.38 KB gzip HTML |
| Dev transport | `npm run dev` at `localhost:5173`; `vite.config.ts` proxies `/api` → `http://127.0.0.1:8000` |

Responsibilities and files:

| Path | Purpose |
| --- | --- |
| `src/api.ts` | Sole fetch layer: `/api` base, JSON headers, query strings, 204 handling, FastAPI string/array error normalization, network/abort handling, typed methods (`listBooks`, `getBook`, `createBook`, `updateBook`, `deleteBook`, `listAuthors`, `listDewey`, `listProfiles`, `createProfile`, `updateProfile`, `deleteProfile`, `lookupIsbn`, `lookupBooksByTitleAuthor`, reading/import helpers); profile-scoped calls pass `profile_id` |
| `src/types.ts` | TypeScript API shapes mirroring `app/schemas.py` (`Book`, `Author`, `Division`, `DeweyClass`, `BookInput`, `BookFilters`, `IsbnLookup`, `BookLookupCandidate`, `Reading`, `Profile`) |
| `src/covers.ts` | `sharpCoverUrl`: upgrades provider cover URLs for display (Open Library S/M→L, Google Books http→https and zoom 1/2→3) without changing stored data |
| `src/wheel.ts` | Circular offset/wrap helpers and visible-wheel index window for the kiosk selector |
| `src/components/WheelSelector.tsx` | Dependency-free 3D cover wheel: drag/inertia/snap, keyboard/Previous/Next/Open, live selected panel, cover fallback |
| `src/shelving.ts` | Collection options, editable call-code suggestion (`YA SHU`/`FIC SHU`), DDC→division mapping, list shelf summary (`YA Fiction · YA SHU · DDC 813.6`) |
| `src/reading.ts` | Five MAL-like reading status labels/options (`Want to read`, `Currently reading`, `Completed`, `On hold`, `Dropped`), `isReadingStatus`, shelves input parsing, row reading summary (`Completed · 4/5`) |
| `src/router.ts` | Typed `parseRoute` for `/`, `/books/new`, `/books/:id`, `/books/:id/edit`, not-found; navigation context (History API `pushState`/`popstate`) |
| `src/components/AppLink.tsx` | Real anchor links using in-app navigation on plain clicks; modifier/right-click/new-tab stay native |
| `src/hooks/useBook.ts` | Cache-first book detail loader; deep links fetch `GET /api/books/{id}` with abort + retry |
| `src/pages/` | `LibraryPage` (List | True list | Wheel toggle; compact List status dropdown remembered per profile; quick per-row status select on main dashboard; List cover rows, True list text-only slim boxes without covers, or wheel; search/author/Dewey/collection filters), `NewBookPage`, `BookPage`, `BookEditPage`, `ReadingPage`, `ImportPage` (Goodreads preview/import + Download Goodreads CSV link), `ProfilesPage` (local profile create/switch/rename/delete + Download backup ZIP link), `NotFoundPage` |
| `src/App.tsx` | Route state/popstate, metadata/profile loading, active local profile in `localStorage`, session `Map` book cache (cleared on profile switch; seeded on open/create/update, forgotten on delete), notice, skip link + full-width sticky header with profile switcher/`aria-current` links |
| `src/components/BookForm.tsx` | Shared Add/Edit form: ISBN lookup/prefill/cover preview; title/author edition finder (`Find editions…`, candidate rows, choose edition prefills cover/ISBN); required title/author/division; optional strict Dewey number, Collection select, Shelf call number + Suggest call code, date/pages/publisher/synopsis; mirrored DDC/division and shelf-code validation; inline errors, server error alert, disabled saving state |
| `src/components/BookDetail.tsx` | Detail view with cover hero/fallback, editorial title/author, rule-bounded metadata ledger, tinted reading band/shelves/review + Update reading link, serif synopsis, Edit link, two-step confirmed Delete, delete error display |
| `src/styles.css` | Editorial reading-room design system (ADR 0010/0011/0013): parchment/forest/gold tokens, **square edges everywhere (no border-radius)**, flat cover-list rows with CSS catalogue numbers and large 6×9rem covers, text-only slim True list boxes (~2.3rem high, no covers), dark spotlight 3D wheel stage with large poster cards, gold-left callout blocks, focus rings, responsive 980/720/560 breakpoints, AA-oriented contrast, reduced-motion rule |
| `src/test/setup.ts` | jest-dom matchers + Testing Library cleanup for Vitest |
| `src/api.test.ts`, `src/App.test.tsx` | API client tests (mocked fetch) and UI behavior/integration tests (mocked API module) |
| `vite.config.ts` | React plugin, dev proxy, Vitest jsdom setup |
| `tsconfig.json` | Strict TypeScript (`strict`, no unused locals/params, `verbatimModuleSyntax`) |
| `index.html`, `public/favicon.svg` | App shell title/meta and book favicon |

UI conventions:

- **Components never call `fetch`.** All requests go through `src/api.ts`.
- **Real pages, tiny router.** List, add, detail, edit, and not-found views are
  routed with the History API and semantic `AppLink` anchors (ADR 0004);
  detail is cache-first from `App` and deep links fetch by id with retry.
- **Local state first.** Filters/search live in `LibraryPage`, cache/route
  state in `App`; no global state library or external router dependency.
- **Async safety.** List/metadata effects use `AbortController`; cancelled
  requests are ignored by name (works across jsdom/browser realms).
- **Accessible by default.** Real buttons, labelled inputs, pressed state on
  book cards, error alerts, polite status regions, keyboard-friendly
  confirmation for deletes, visible focus, reduced-motion support.
- **No stale selection.** Changing filters closes an open edit/detail panel.

### 3.2 Backend layers

Request flow for a write:

```
React form (BookForm) → api.ts POST /api/books (JSON body)
  → schemas.py BookCreate validation (422 naming the field on bad input)
  → router: checks Dewey division exists (422 if not)
  → crud.create_book: find or create author, insert book, commit
  → BookRead response: 201 Created with nested author + division
```

| Layer | File(s) | Responsibility |
| --- | --- | --- |
| Entry point | `app/main.py` | FastAPI app, lifespan startup (create tables + seed), CORS, router registration, `/health` |
| Settings | `app/config.py` | `DATABASE_URL`, `CORS_ORIGINS`, `COVERS_DIR` from env/`.env` via pydantic-settings |
| Migrations | `alembic.ini`, `migrations/env.py`, `migrations/versions/0001_baseline.py`, `0002_isbn_covers.py`, `app/migrations.py` | Alembic revisions (forward-only); startup upgrade; stamps pre-Alembic M1 databases then upgrades preserving rows |
| Database plumbing | `app/database.py` | Engine, session factory, `get_db()` yield dependency, SQLite `PRAGMA foreign_keys = ON` connect hook, `Base` |
| ISBN helpers | `app/isbn.py` | Strip/normalize ISBN-10/13, validate checksums, convert forms (979 → no ISBN-10) |
| ISBN lookup | `app/isbn_lookup.py` | Open Library (`/isbn/{isbn}.json` + author + cover ID) → Google Books fallback; fixed URLs, 8 s timeout, User-Agent, careful parsing, only same-provider HTTPS redirects (Open Library redirects ISBNs to `/books/OL…M.json`) |
| Title/author lookup | `app/title_lookup.py` | Reverse search by title/author: Open Library `/search.json` → Google Books volumes fallback; shared fixed-URL JSON client; normalized ISBN-13/10 preference, https cover upgrade, date/page caps, max 5 deduped `BookLookupCandidate`s |
| Tables | `app/models.py` | `DeweyClass`, `DeweyDivision`, `DeweySection`, `Author`, `Book`, `BookImage`, `Tag`, `book_tags`, `Profile` (local, no password), `Shelf`, `ReadingEntry`, `reading_entry_shelves`, `IsbnLookupCache` |
| Schemas | `app/schemas.py` | Input/output validation and JSON shapes (`BookCreate`, `BookUpdate`, `BookRead`, `AuthorRead`, `DeweyClassRead`, `DivisionRead`) |
| Database operations | `app/crud.py` | Pure DB logic, no HTTP: authors, Dewey tree, local profiles CRUD + backfill/delete scope, books, reading/shelves; joined queries avoid N+1; escaped search/filter/pagination; cascade delete images |
| Routers | `app/routers/books.py`, `authors.py`, `dewey.py`, `isbn.py`, `lookup.py`, `profiles.py`, `tags.py`, `covers.py`, `backup.py`, `reading.py`, `imports.py`, `exports.py` | HTTP endpoints, shared `get_book_or_404`/`ProfileId` deps, status codes/error mapping; ISBN cache; reverse lookup; profiles; tags; cover upload/serve; backup ZIP; PATCH reading; Goodreads import and CSV export |
| Reading/import/export | `app/goodreads_import.py`, `app/goodreads_export.py` | CSV parser/validator, per-row errors/warnings, idempotent book matching (Goodreads ID → ISBN → title+author), fill-missing metadata, shelves/status/rating/dates mapping; profile CSV export with 23 standard Goodreads columns (On hold/Dropped map to `to-read`) |
| Seed | `app/seed.py` | Idempotent DDC 23 class/division labels (200s corrected) |
| Legacy import | `scripts/migrate_legacy_db.py` | One-time copy from old `book_store`/`author_information`/`ddc_*` schema into new tables; original file read-only |

#### Backend design rules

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
- **Startup once.** Alembic upgrade + seed run once in the app lifespan, not
  on every request.
- **Forward-only migrations.** Writer edits `models.py` plus a new numbered
  migration; startup stamps pre-Alembic M1 DBs at baseline/head when needed.
- **Provider calls are bounded.** Only fixed Open Library/Google URL templates
  are fetched server-side (timeout, User-Agent, redirects allowed only to
  allowlisted provider HTTPS hosts); results cached for 30 days by ISBN-13;
  browser never calls providers directly.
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
  isbn_10       TEXT NULL (10 chars, indexed; NULL for 979 ISBN-13)
  isbn_13       TEXT NULL (13 chars, indexed)
  publisher     TEXT NULL (200 chars)
  page_count    INTEGER NULL (checked 1..20000 at API edge)
  cover_url     TEXT NULL (http(s) URL, max 500; no image bytes in SQLite)
  dewey_number  TEXT NULL (strict DDC, e.g. 813.6; must belong to division)
  collection    TEXT NULL (80 chars, indexed; e.g. YA Fiction)
  call_number   TEXT NULL (40 chars, uppercase; local shelf code e.g. YA SHU)
  author_id     INTEGER FK authors.id NOT NULL (indexed)
  division_id   INTEGER FK ddc_divisions.id NOT NULL (indexed)
  created_at    DATETIME NOT NULL (DB default)
  updated_at    DATETIME NULL (bumped on update)

book_images
  id            INTEGER PK AUTOINCREMENT
  book_id       INTEGER FK books.id ON DELETE CASCADE NOT NULL (indexed)
  image_path    TEXT NOT NULL (file path or URL, never image bytes in SQLite)

isbn_lookup_cache                             -- migration 0002 (M2.5)
  isbn_13       TEXT PK (13 chars)
  source        TEXT NOT NULL ('open_library' | 'google_books')
  payload       TEXT NOT NULL (JSON IsbnLookup)
  fetched_at    DATETIME NOT NULL (30-day freshness check)

books.goodreads_book_id INTEGER NULL (indexed; migration 0004)

profiles                                      -- migration 0004 (M3)
  id            INTEGER PK AUTOINCREMENT (default 1 = Owner)
  name          TEXT NOT NULL UNIQUE
  created_at    DATETIME NOT NULL

shelves
  id            INTEGER PK AUTOINCREMENT
  profile_id    INTEGER FK profiles.id NOT NULL (indexed)
  name          TEXT NOT NULL (UNIQUE per profile)
  created_at    DATETIME NOT NULL

reading_entries
  id            INTEGER PK AUTOINCREMENT
  profile_id    INTEGER FK profiles.id NOT NULL (indexed)
  book_id       INTEGER FK books.id ON DELETE CASCADE NOT NULL (indexed)
  status        TEXT NOT NULL DEFAULT 'want_to_read' CHECK want_to_read|reading|read|on_hold|dropped
  rating        INTEGER NULL CHECK 1..5
  review        TEXT NULL
  private_notes TEXT NULL
  date_added/date_started/date_read DATE NULL
  current_page  INTEGER NULL CHECK >= 0
  owned_copies  INTEGER NOT NULL DEFAULT 1 CHECK >= 0
  read_count    INTEGER NOT NULL DEFAULT 0 CHECK >= 0
  created_at    DATETIME NOT NULL
  updated_at    DATETIME NULL
  UNIQUE(profile_id, book_id)

reading_entry_shelves
  reading_entry_id INTEGER FK reading_entries.id ON DELETE CASCADE PK
  shelf_id         INTEGER FK shelves.id ON DELETE CASCADE PK
```

Planned additive fields (documented in ADRs when introduced):
`isbn_10`, `isbn_13` (normalized), `publisher`, `page_count`, `language`,
`cover_url`/local cover path, `dewey_number` full call number, `section_id`,
`location`/`shelf`; reading tables for accounts/profiles, reading status,
ratings, reviews, shelves/tags, dates; Goodreads source id for idempotent
import.

### Invariants

- **Dewey labels match DDC summaries**; 200s use divisions (210 Philosophy and
  Theory of Religion … 290 Other Religions), not the old 29x section labels.
- **Authors are reused case-insensitively** (trim whitespace; compare lower).
- **Books with the same title stay separate**; deletes/updates use `id`.
- **Deleting a book removes its image rows** (cascade + ORM relationship).
- **Legacy database is never modified** by migration; the script creates the
  target file.
- **ISBNs are stored in normalized form** (`isbn_10` and `isbn_13`); 979
  ISBN-13s have no ISBN-10. Invalid ISBNs or non-http(s) cover URLs are
  rejected with 422 by API schemas; server startup migrates existing DBs
  without altering existing books.
- **Strict DDC and local shelving are separate.** `dewey_number` obeys DDC
  notation and division ownership (`floor(first3/10)*10 == division_id`);
  `collection` + `call_number` describe local shelving (e.g. YA Fiction / YA
  SHU). Blank strings normalize to NULL; PATCH nulls clear fields.
- **Publication dates from providers may be approximate** (year-only → Jan 1);
  cover URLs are provider HTTPS hotlinks or validated local `/api/covers/...`
  upload paths; local cover files live under `COVERS_DIR` (git-ignored) and
  are included in backup ZIPs. Home location and shared tags are catalogue
  metadata across profiles; reading entries/shelves remain per profile.

## 5. Folder map

```
.
├── app/
│   ├── __init__.py
│   ├── main.py          builds app: lifespan, CORS, routers, /health
│   ├── config.py        settings from env/.env
│   ├── database.py      engine, SessionLocal, get_db, FK hook, Base
│   ├── models.py        SQLAlchemy tables
│   ├── schemas.py       Pydantic request/response schemas
│   ├── crud.py          database operations (no HTTP)
│   ├── seed.py          Dewey classes/divisions seed (DDC 23 labels)
│   ├── migrations.py    startup Alembic upgrade + pre-Alembic stamping
│   ├── isbn.py          ISBN-10/13 validation + normalization
│   ├── isbn_lookup.py   Open Library → Google Books provider service
│   ├── title_lookup.py  title/author → candidate editions/ISBNs/covers
│   └── routers/
│       ├── books.py     /api/books (profile-scoped responses)
│       ├── authors.py   /api/authors
│       ├── dewey.py     /api/dewey
│       ├── isbn.py      /api/isbn/{isbn}
│       ├── lookup.py    /api/lookup
│       ├── profiles.py  /api/profiles (+ ProfileId dependency)
│       ├── reading.py   /api/books/{id}/reading
│       ├── imports.py   /api/import/goodreads
│       └── exports.py   /api/export/goodreads
├── alembic.ini
├── migrations/
│   ├── env.py
│   └── versions/
│       ├── 0001_baseline.py
│       ├── 0002_isbn_covers.py
│       ├── 0003_shelving.py
│       ├── 0004_reading_tracker.py
│       ├── 0005_reading_statuses.py
│       ├── 0006_home_location.py
│       └── 0007_tags.py
├── frontend/
│   ├── src/
│   │   ├── App.tsx              route state, book cache, metadata/profiles, notices
│   │   ├── router.ts            parseRoute + navigation context
│   │   ├── main.tsx             React mount
│   │   ├── api.ts               typed fetch layer + error normalization
│   │   ├── types.ts             API types mirroring schemas.py
│   │   ├── styles.css           design tokens + responsive/accessibility CSS
│   │   ├── hooks/useBook.ts     cache-first deep-link loader + retry (profile-aware)
│   │   ├── pages/               Library, NewBook, Book, BookEdit, Reading, Import, Profiles, NotFound
│   │   ├── components/
│   │   │   ├── AppLink.tsx      real-anchor History navigation
│   │   │   ├── BookForm.tsx     shared Add/Edit form with ISBN/edition lookup
│   │   │   ├── BookDetail.tsx   detail view, cover fallback, confirmed delete
│   │   │   ├── WheelSelector.tsx kiosk 3D cover wheel + controls
│   │   │   └── WheelSelector.test.tsx wheel interaction tests
│   │   ├── test/setup.ts        Vitest/RTL setup
│   │   ├── api.test.ts          API client tests (mocked fetch)
│   │   ├── router.test.ts       route parser tests
│   │   ├── shelving.ts          call-code suggestion / DDC mapping / summary helpers
│   │   ├── shelving.test.ts     shelving helper tests
│   │   ├── reading.ts           reading status labels / shelf input / summaries
│   │   ├── reading.test.ts      reading helper tests
│   │   ├── wheel.ts             circular offset / visible-window helpers
│   │   ├── wheel.test.ts        wheel helper tests
│   │   └── App.test.tsx         routed UI + List/Wheel integration tests
│   ├── public/favicon.svg
│   ├── index.html
│   ├── vite.config.ts   React plugin, /api dev proxy, Vitest jsdom config
│   ├── tsconfig.json    strict TypeScript
│   ├── package.json / package-lock.json / README.md
├── scripts/
│   ├── migrate_legacy_db.py   one-time old bookshelf.db → new schema
│   └── __init__.py
├── tests/
│   ├── conftest.py      fresh temp DB per test
│   ├── test_books.py
│   ├── test_dewey_and_authors.py
│   ├── test_migration.py
│   ├── test_isbn.py
│   ├── test_isbn_api.py
│   ├── test_shelving.py
│   ├── test_reading.py
│   ├── test_goodreads_import.py
│   ├── test_goodreads_export.py
│   ├── test_title_lookup.py
│   └── test_profiles.py
├── docs/                architecture, roadmap, style, development, ADRs, reviews
├── DOCUMENTATION/       original owner notes/reference images
├── .github/             CI workflow + PR template
├── requirements.txt     runtime deps
├── requirements-dev.txt runtime + pytest/httpx/ruff
├── pyproject.toml       ruff + pytest config
├── .env.example
├── CONTRIBUTING.md
├── CHANGELOG.md
└── README.md
```

Local-only and git-ignored: `deepseek.md`, `AGENTS.md`, `opencode.jsonc`,
`.opencode/`, `docs/HANDOFF.md`, `docs/skills.md`, `Bookshelf API explained.html`,
`Research Papers/`, `venv/`, `frontend/node_modules/`, `frontend/dist/`,
`data/`, `*.db`, `.env`.

## 6. API surface (M1–M5)

| Method | Path | Behavior | Success |
| --- | --- | --- | --- |
| GET | `/health` | Liveness | 200 `{"status":"ok"}` |
| GET | `/api/books?search=&author_id=&division_id=&collection=&reading_status=&tag=&profile_id=&skip=&limit=` | List/search books; `tag` filters shared tag case-insensitively; `reading_status` accepts want_to_read/reading/read/on_hold/dropped for selected profile | 200 / 404 / 422 |
| GET | `/api/tags` | Shared library tags attached to at least one book (alphabetical) | 200 |
| GET | `/api/backup` | Download full local backup ZIP: consistent SQLite snapshot + manifest + referenced local cover files | 200 / 404 / 500 |
| POST | `/api/books` | Create book (JSON body) | 201 `BookRead` |
| GET | `/api/books/{book_id}` | One book | 200 / 404 |
| PATCH | `/api/books/{book_id}` | Partial update | 200 / 404 / 422 |
| DELETE | `/api/books/{book_id}` | Delete book + images | 204 / 404 |
| GET | `/api/authors` | All authors sorted by name | 200 |
| GET | `/api/authors/{author_id}` | One author | 200 / 404 |
| GET | `/api/dewey` | Classes nested with divisions (+ display `code`) | 200 |
| GET | `/api/isbn/{isbn}` | Normalize ISBN, serve cached lookup or fetch Open Library → Google Books; metadata only (not saved) | 200 / 404 / 422 / 502 |
| GET | `/api/lookup?title=&author=` | Reverse lookup: up to 5 matching editions with ISBNs/covers from Open Library search → Google Books fallback; metadata only (not saved) | 200 / 422 / 502 |
| PATCH | `/api/books/{book_id}/reading` | Partial reading entry update for `profile_id` (default 1; status `want_to_read`/`reading`/`read`/`on_hold`/`dropped`, rating, review, notes, dates, pages, copies, read count, shelves); returns updated BookRead | 200 / 404 / 422 |
| POST | `/api/import/goodreads` | Multipart Goodreads CSV preview (`dry_run=true` default) or confirmed import (`dry_run=false`) for `profile_id`; optional `division_id`, `collection` | 200 / 404 / 413 / 422 |
| GET | `/api/export/goodreads?profile_id=` | Download the selected profile’s reading data as Goodreads-compatible CSV (23 columns; On hold/Dropped map to `to-read`) | 200 / 404 |
| GET | `/api/covers/{filename}` | Serve validated locally uploaded cover (safe generated filename, immutable cache) | 200 / 404 |
| POST | `/api/books/{book_id}/cover` | Upload PNG/JPEG/WebP cover (multipart, max 2 MB), replace local file, return BookRead for profile | 200 / 404 / 413 / 422 |
| DELETE | `/api/books/{book_id}/cover` | Clear cover URL and delete local cover file if local | 200 / 404 |
| GET | `/api/profiles` | List local profiles (default first, `is_default`) | 200 |
| POST | `/api/profiles` | Create local profile `{name}` and backfill default reading entries | 201 / 422 |
| PATCH | `/api/profiles/{profile_id}` | Rename a local profile | 200 / 404 / 422 |
| DELETE | `/api/profiles/{profile_id}` | Delete a custom profile + its reading data; default protected | 204 / 404 / 409 |

## 7. Security and privacy posture

- **Local by default.** Server can bind loopback; SQLite file lives outside
  git. No secrets in repo; `.env` ignored.
- **Input validation at boundaries** via Pydantic schemas + DB constraints.
- **SQL injection resistant** via ORM/bound parameters.
- **Frontend safety.** React escapes text automatically; no
  `dangerouslySetInnerHTML`; API errors surface as text; no tokens or secrets
  in the bundle.
- **External services (ISBN lookup M2.5; title/author search M3.6)** are
  server-side only, constructed from fixed provider URLs (never arbitrary user
  URLs), with an 8 s timeout, one-hop allowlisted HTTPS redirect handling, a
  descriptive User-Agent, query encoding, 30-day SQLite ISBN cache (reverse
  search is live/uncached), and source attribution. Cover URLs must be
  http(s) (max 500 chars) and are never stored as blobs in SQLite; `book_images`
  remains for future gallery uploads. Search candidates are suggestions only
  and are never saved until the owner submits the form.
- **Goodreads import (future)** validates CSV rows, limits upload size, is
  idempotent, and never executes imported text; reviews/notes are displayed
  escaped by React.
- **Local profiles (M4, ADR 0009)** are names, not authentication: the app
  stays loopback-only by default; profiles have no passwords, names are unique
  ignoring case, the default profile (`id=1`) cannot be deleted, and deleting a
  custom profile removes only its reading entries/shelves. Anyone with local
  browser/API access can switch profiles and edit the shared catalogue; do not
  expose beyond loopback without a new auth ADR and password/session design.

## 8. External integrations research notes

- **Goodreads (M3):** public API retired (no new keys; profile feed withdrawn);
  library **Export Library CSV** is the supported path for porting a library in
  2026. Format: Goodreads Book Id, Title, Author, Additional Authors, ISBN,
  ISBN13, My Rating, Average Rating, Publisher, Binding, Number of Pages, Year
  Published, Original Publication Year, Date Read, Date Added, Bookshelves,
  Bookshelves with positions, Exclusive Shelf, My Review, Spoiler, Private
  Notes, Read Count, Owned Copies.
- **ISBN metadata (implemented M2.5, ADR 0003):** Open Library edition JSON
  (`/isbn/{isbn}.json`), author records, and covers by cover ID
  (`/b/id/{cover_id}-L.jpg`; ISBN-keyed cover lookups are rate-limited to ~100
  requests/IP per 5 min; identify app with `User-Agent`); Google Books fallback
  (`/books/v1/volumes?q=isbn:{isbn}&maxResults=1`; no key needed initially,
  quota applies). ISBN-10/13 checksums validated and normalized; results cached
  30 days in `isbn_lookup_cache`. Year-only provider dates become Jan 1.
- **Dewey Decimal Classification:** DDC is maintained/licensed by OCLC; use
  public summary class/division labels with attribution and avoid copying
  proprietary full schedules. Record chosen labels and source in an ADR when
  extending seed data.

## 9. Verification and change discipline

- **Backend gate:** `ruff check .`, `ruff format --check .`, Alembic
  upgrade + `alembic check`, `pytest` (ISBN/provider/cache, shelving/call
  numbers, reading/shelves/statuses/import/export round-trip, reverse
  title/author lookup, local profiles/isolation/delete, covers, tags, backup/
  restore; fresh temp DB + temp covers dir per test; **92 tests**) with
  `ruff check .` and `ruff format --check .`.
- **Frontend gate (Node 22.22.2+):** `npm run lint`, `npm run typecheck`,
  `npm run test` (Vitest/RTL; **63 tests**), `npm run build`.
- **Live dev smoke:** backend on `127.0.0.1:8000` + `npm run dev`; confirm
  `/api` proxy reaches uvicorn (`/api/dewey` 200, book create/list 201/200).
- Every PR uses the template, updates roadmap/changelog/docs, and adds a dated
  senior review note in `docs/reviews/`.
