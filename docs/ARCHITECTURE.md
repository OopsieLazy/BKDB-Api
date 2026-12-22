# Architecture

> **Status:** Current through **M2 React frontend foundation** (2026-12-22),
> on top of M1 backend refactor and M0 foundation. Features are tracked in
> [`ROADMAP.md`](ROADMAP.md). Key decisions are in
> [`decisions/`](decisions/) (ADR 0001 architecture, ADR 0002 frontend).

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
| Tests | Vitest + Testing Library + jsdom (2 files, 18 tests) |
| Lint | oxlint (clean, zero warnings) |
| Build (M2) | 73.45 KB gzip JS (`index-DkST2v5y.js`), 2.63 KB gzip CSS (`index-C2DcCDbv.css`), 0.38 KB gzip HTML |
| Dev transport | `npm run dev` at `localhost:5173`; `vite.config.ts` proxies `/api` → `http://127.0.0.1:8000` |

Responsibilities and files:

| Path | Purpose |
| --- | --- |
| `src/api.ts` | Sole fetch layer: `/api` base, JSON headers, query strings, 204 handling, FastAPI string/array error normalization, network/abort handling, typed methods (`listBooks`, `createBook`, `updateBook`, `deleteBook`, `listAuthors`, `listDewey`) |
| `src/types.ts` | TypeScript API shapes mirroring `app/schemas.py` (`Book`, `Author`, `Division`, `DeweyClass`, `BookInput`, `BookFilters`) |
| `src/App.tsx` | Library loading, search form, author/Dewey filters with clear, "Load more" pagination (`skip`/`limit`, 12 per page), loading/empty/error/retry states, selection and view/edit/add panel modes, local list updates, polite notice, semantic header/brand |
| `src/components/BookForm.tsx` | Shared Add/Edit form: required title/author/division, optional date/synopsis, inline field errors, `aria-invalid`/`aria-describedby`, server error alert, disabled saving state |
| `src/components/BookDetail.tsx` | Detail view with Dewey class/division, formatted dates, synopsis, Edit action, two-step confirmed Delete, delete error display |
| `src/styles.css` | Design tokens, paper-green visual system, focus rings, responsive two-column → single-column layout, AA contrast, reduced-motion rule |
| `src/test/setup.ts` | jest-dom matchers + Testing Library cleanup for Vitest |
| `src/api.test.ts`, `src/App.test.tsx` | API client tests (mocked fetch) and UI behavior/integration tests (mocked API module) |
| `vite.config.ts` | React plugin, dev proxy, Vitest jsdom setup |
| `tsconfig.json` | Strict TypeScript (`strict`, no unused locals/params, `verbatimModuleSyntax`) |
| `index.html`, `public/favicon.svg` | App shell title/meta and book favicon |

UI conventions:

- **Components never call `fetch`.** All requests go through `src/api.ts`.
- **Local state first.** Filters/search/selection live in `App`; no global
  state library or router until navigation needs them (ADR 0002).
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
| Settings | `app/config.py` | `DATABASE_URL`, `CORS_ORIGINS` from env/`.env` via pydantic-settings |
| Database plumbing | `app/database.py` | Engine, session factory, `get_db()` yield dependency, SQLite `PRAGMA foreign_keys = ON` connect hook, `Base` |
| Tables | `app/models.py` | `DeweyClass`, `DeweyDivision`, `DeweySection`, `Author`, `Book`, `BookImage` |
| Schemas | `app/schemas.py` | Input/output validation and JSON shapes (`BookCreate`, `BookUpdate`, `BookRead`, `AuthorRead`, `DeweyClassRead`, `DivisionRead`) |
| Database operations | `app/crud.py` | Pure DB logic, no HTTP: authors, Dewey tree, books; joined queries avoid N+1; escaped search/filter/pagination; cascade delete images |
| Routers | `app/routers/books.py`, `authors.py`, `dewey.py` | HTTP endpoints, shared `get_book_or_404` dependency, status codes, error mapping |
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
  Theory of Religion … 290 Other Religions), not the old 29x section labels.
- **Authors are reused case-insensitively** (trim whitespace; compare lower).
- **Books with the same title stay separate**; deletes/updates use `id`.
- **Deleting a book removes its image rows** (cascade + ORM relationship).
- **Legacy database is never modified** by migration; the script creates the
  target file.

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
│   └── routers/
│       ├── books.py     /api/books
│       ├── authors.py   /api/authors
│       └── dewey.py     /api/dewey
├── frontend/
│   ├── src/
│   │   ├── App.tsx              library shell, filters, panel modes, states
│   │   ├── main.tsx             React mount
│   │   ├── api.ts               typed fetch layer + error normalization
│   │   ├── types.ts             API types mirroring schemas.py
│   │   ├── styles.css           design tokens + responsive/accessibility CSS
│   │   ├── components/
│   │   │   ├── BookForm.tsx     shared Add/Edit form with validation
│   │   │   └── BookDetail.tsx   detail view + confirmed delete
│   │   ├── test/setup.ts        Vitest/RTL setup
│   │   ├── api.test.ts          API client tests (mocked fetch)
│   │   └── App.test.tsx         UI behavior/integration tests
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
│   └── test_migration.py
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
`*.db`, `.env`.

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
- **Frontend safety.** React escapes text automatically; no
  `dangerouslySetInnerHTML`; API errors surface as text; no tokens or secrets
  in the bundle.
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

- **Backend gate:** `ruff check .`, `ruff format --check .`, `pytest` (fresh
  temp DB per test; migration, FK, validation, CORS, seed-once tests; 21 tests).
- **Frontend gate:** `npm run lint`, `npm run typecheck`, `npm run test`
  (Vitest/RTL; 18 tests), `npm run build`.
- **Live dev smoke:** backend on `127.0.0.1:8000` + `npm run dev`; confirm
  `/api` proxy reaches uvicorn (`/api/dewey` 200, book create/list 201/200).
- Every PR uses the template, updates roadmap/changelog/docs, and adds a dated
  senior review note in `docs/reviews/`.
