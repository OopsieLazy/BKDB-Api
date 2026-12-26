# Development guide

A beginner-friendly handbook for running, changing, and verifying Bookshelf
(backend + frontend).

## 1. Toolchain

| Tool | Minimum | Verified with |
| --- | --- | --- |
| Python | 3.11+ | 3.14.2 |
| pip / venv | bundled with Python | bundled |
| Node.js | 22.22.2+ (Vitest 5/jsdom 31; `.nvmrc` pins 22) | 22.24.0 |
| npm | 10+ | 10.9.9 |
| Alembic | installed from `requirements.txt` | startup migrations + CLI |
| httpx | installed from `requirements.txt` | runtime provider calls + test client |
| ruff | installed from `requirements-dev.txt` | latest from requirements |
| pytest | installed from `requirements-dev.txt` | latest from requirements |
| Git | recent | 2.45.1 |
| oxlint / Vitest / Testing Library | installed from `frontend/package-lock.json` | locked versions |

## 2. First-time setup

From the repository root:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
cd frontend
npm install
```

Linux/macOS activation: `source venv/bin/activate`.

Copy `.env.example` to `.env` only if you want to change backend defaults
(`.env` is ignored by git).

## 3. Everyday commands

### Backend (from repo root, venv active)

| Command | What it does |
| --- | --- |
| `uvicorn app.main:app --reload` | Start the API at <http://127.0.0.1:8000> (runs Alembic migrations + Dewey seed at startup) |
| `alembic upgrade head` | Apply migrations manually using `DATABASE_URL` (same migrations startup runs) |
| `alembic history` | Show migration revisions (`0001_baseline`, `0002_isbn_covers`, ...) |
| `ruff check .` | Lint Python |
| `ruff format --check .` | Verify formatting (use `ruff format .` to apply) |
| `pytest` | Run all backend tests (92 tests; fresh temp DB + covers dir per test) |
| `python scripts/migrate_legacy_db.py old.db --output bookshelf.db` | One-time import from the original single-file DB schema |

Open <http://127.0.0.1:8000/docs> for Swagger UI or `/redoc` for ReDoc.

### Frontend (from `frontend/`)

| Command | What it does |
| --- | --- |
| `npm run dev` | Vite dev server at <http://localhost:5173>, proxies `/api` → `http://127.0.0.1:8000` |
| `npm run lint` | oxlint |
| `npm run typecheck` | `tsc --noEmit` in strict mode |
| `npm run test` | Vitest + Testing Library (63 tests) |
| `npm run test:watch` | Vitest in watch mode |
| `npm run build` | Type-check + production build into `frontend/dist/` (ignored) |
| `npm run preview` | Preview the built `dist/` (uses its own server; API proxy is configured only for dev) |

Run the backend in one terminal and `npm run dev` in another. The Vite config
file is `vite.config.ts` (there must be no leftover `vite.config.js`, because
Vite would load the JS one instead and the `/api` proxy would disappear).

### Library views (M3.5+)

The library toolbar has a **List | True list | Wheel** toggle. List is the
default 12-per-page cover list with Load more. **True list** is a dense
text-only view of slim bordered boxes (title + author + status select, no
covers) with the same filters and Load more. Wheel fetches all filtered books
(up to API limit 200) and renders a circular 3D cover wheel: drag horizontally
or use ←/→/Home/End on the focused wheel; Enter, the center cover, or **Open
book details** opens the selected `/books/:id`. Clicking a side cover spins it
to the center; `prefers-reduced-motion` snaps without animation.

### Title/author lookup (M3.6+)

On `/books/new` and `/books/:id/edit`, type a title (and optionally author) and
press **Find editions for cover & ISBN**. The backend calls
`GET /api/lookup?title=...&author=...` (Open Library search, Google Books
fallback) and returns up to five candidate editions. Each row shows the cover
fallback, year, publisher, ISBN, and provider; **Use this edition** prefills
the form fields, cover preview, and ISBN. Review the fields and save normally;
nothing is saved by the lookup itself. If no edition matches, keep the typed
fields or enter an ISBN and use **Look up ISBN**.

### Backups & restore (M5.4+)

- `GET /api/backup` (and **Download backup (ZIP)** on `/profiles`) returns a
  ZIP containing `manifest.json` (`bookshelf-backup/1`), a consistent SQLite
  online snapshot (`bookshelf.db`), and referenced local cover files under
  `covers/`. Backups contain all profiles/private notes and local covers: keep
  them private.
- Restore while the API server is **stopped**:
  ```powershell
  python scripts/restore_backup.py bookshelf-backup-YYYYMMDD-HHMMSS.zip
  python scripts/restore_backup.py backup.zip --database bookshelf.db --covers-dir data/covers --force
  ```
  The script validates archive entries, manifest, size caps, cover filenames
  and SQLite integrity; existing DB/covers are refused without `--force`, and
  `--force` keeps `<name>.pre-restore-<timestamp>` safety copies first. See
  `docs/decisions/0017-backup-restore.md`.

### Shared library tags (M5.2+)

Books can carry shared library tags (e.g. `favorites`, `signed copy`) through
`tags: [..]` on create/PATCH and `GET /api/books?tag=...` or search. Tags are
catalogue metadata shared by all profiles, separate from per-profile reading
shelves. `GET /api/tags` returns tags currently attached to at least one book;
the library toolbar has a **Tag** filter and the book form/detail show tags.
Migration `0007_tags` creates `tags`/`book_tags`; see
`docs/decisions/0015-shared-library-tags.md`.

### Local profiles (M4+)

The header **Profile** selector switches the active local profile and remembers
it in this browser (`localStorage` key `bookshelf.activeProfileId`). The `/profiles`
page lets you create, rename, switch, and delete custom profiles. These are
local names with no passwords for private localhost use: the book catalogue is
shared, while reading entries and shelves belong to one profile. The default
profile (`Owner`, id 1) can be renamed but not deleted; deleting a custom
profile removes only its reading data, not books. Profile-aware API calls use
`?profile_id=` (default 1); for example `GET /api/books?profile_id=2`,
`PATCH /api/books/1/reading?profile_id=2`, and
`POST /api/import/goodreads?dry_run=false&division_id=810&profile_id=2`.
Unknown profile ids return 404. Do not expose this build to a LAN or the
internet without adding real authentication (new ADR first).

### Visual system (M4.5+)

The UI uses an editorial reading-room design system (ADR 0010/0011): warm
parchment/forest-green/antique-gold tokens, serif display headings with sans
data text, square edges everywhere (no border-radius), a full-width sticky
desktop header (static on phones) with a skip link and `aria-current` page
styling, a flat numbered catalogue list with large covers (provider URLs
upgraded for sharpness via `src/covers.ts`), a dark forest spotlight stage for
the kiosk wheel with larger poster cards, and top-ruled panels with gold-left
callout blocks for forms, edition/profile finders, cover previews, import
reports, and confirmations. Visual work stays CSS/display-only (no framework,
remote fonts, or runtime visual effects), keeps reduced-motion support, and
does not change API behavior. Owner desktop visual review/tweaks and the full
browser/axe pass remain follow-ups before release.

### Routed URLs (M2.6+)

- `/` — library list with compact **List** status dropdown (All books, Want to
  read, Currently reading, Completed, On hold, Dropped), quick per-row status
  select, search/author/Dewey/collection filters, Load more / Wheel
- `/books/new` - add form (ISBN lookup, title/author edition lookup, cover preview, DDC/collection/shelf code)
- `/books/:id` - book detail (deep links fetch `GET /api/books/{id}`)
- `/books/:id/edit` - edit form
- `/books/:id/reading` - reading tracker editor (status, rating, dates, shelves, review)
- `/import` - Goodreads CSV preview + import and **Download Goodreads CSV** export (active profile)
- `/profiles` - local profiles: create/switch/rename/delete (default protected)
- anything else — not-found page with a link home

Vite dev serves `index.html` for these browser paths automatically. A
production host (M7) must also fall back to `index.html` for non-`/api` paths,
otherwise refreshing `/books/1` returns 404.

## 4. Environment variables

Read in `app/config.py` via pydantic-settings (`.env` supported):

| Variable | Default | Meaning |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./bookshelf.db` | SQLAlchemy database URL. The SQLite file is local-only and ignored by git. |
| `COVERS_DIR` | `data/covers` | Local uploaded cover-image directory (ignored by git via `data/`); served at `/api/covers/<filename>`. Include in backups. |
| `CORS_ORIGINS` | `["http://localhost:5173","http://127.0.0.1:5173","http://localhost:3000"]` | Browser origins allowed to call the API directly (JSON list in `.env`). |

Example `.env`:

```dotenv
DATABASE_URL=sqlite:///./bookshelf.db
CORS_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173"]
```

**Note:** relative SQLite paths resolve from the directory you launch uvicorn
in. Run from the project root or set an absolute `DATABASE_URL`.

## 5. Where data lives

- Local DB: `bookshelf.db` in the project root by default (git-ignored).
- Tests: each backend test uses a throwaway temporary SQLite file; your real
  database is never touched. Frontend tests mock the API layer/`fetch`.
- `scripts/` — `migrate_legacy_db.py` one-time old DB import;
  `restore_backup.py` offline validated backup restore (ADR 0017)
- Covers/images: provider covers are hotlinked HTTPS URLs; uploaded covers are
  validated (PNG/JPEG/WebP magic bytes, max 2 MB) and stored as generated files
  under `COVERS_DIR` (`data/covers`, ignored) with `/api/covers/...` URL;
  cover bytes never live in SQLite. Backup/restore must include `COVERS_DIR`.
- Legacy DB: keep your original `bookshelf.db` backed up; migration reads it
  and writes a new file, never modifies the original.

### Migrating the old single-file database

The original `main.py` created tables named `book_store`, `author_information`,
`images`, `ddc_class`, `ddc_division`, `ddc_section`. The new app uses
`books`, `authors`, `book_images`, `ddc_classes`, `ddc_divisions`,
`ddc_sections`.

```powershell
python scripts/migrate_legacy_db.py "C:\path\to\old\bookshelf.db" --output bookshelf.db
```

The script reads the old file read-only, copies authors/books/images if
present, seeds the corrected Dewey classes/divisions, and reports counts. It
refuses to overwrite an existing output file unless `--force` is passed.

## 5.1 Database migrations (M2.5+)

Alembic lives in `migrations/` with revisions:
- `0001_baseline` — Dewey tables, authors, books, book_images (M1 schema)
- `0002_isbn_covers` — `books.isbn_10/isbn_13/publisher/page_count/cover_url`
  + indexes and `isbn_lookup_cache`
- `0003_shelving` — `books.dewey_number/collection/call_number` + collection
  index (strict DDC number separate from local shelving labels)
- `0004_reading_tracker` — profiles (default Owner), shelves, reading entries,
  reading-entry shelves join, `books.goodreads_book_id`; backfills a reading
  entry for every existing book
- `0005_reading_statuses` — expands the reading-entry status CHECK constraint
  to `want_to_read`, `reading`, `read`, `on_hold`, `dropped` via SQLite batch
  table recreation (downgrade folds `on_hold`/`dropped` to `want_to_read`)
- `0006_home_location` — nullable `books.home_room`, `home_shelf`, `home_box`
  (String 80) for physical home location; searchable and editable in the book
  form/detail
- `0007_tags` — shared `tags` table + `book_tags` join for library-level tags
  (separate from per-profile reading shelves); searchable/filterable

`uvicorn`/`TestClient` startup calls `app.migrations.run_migrations()`. For a
brand-new file it runs all revisions; for an existing M1 database without
`alembic_version` it stamps the baseline (or head if columns already exist) then
upgrades, preserving existing rows. Never edit a released migration; add
`0003_...` for the next schema change.

## 5.2 ISBN lookup notes

`GET /api/isbn/{isbn}` validates/normalizes the ISBN, checks the 30-day SQLite
cache (`isbn_lookup_cache`), then calls Open Library and falls back to Google
Books (8 s timeout, fixed URLs only, descriptive User-Agent). Open Library
redirects `/isbn/{isbn}.json` to `/books/OL…M.json`; the client follows one
redirect only when it stays on an allowlisted provider HTTPS host. Responses
are cached; 422 = invalid ISBN, 404 = no match, 502 = providers unavailable
(Google Books can also return 429 when a shared IP hits its daily quota).
Covers from providers are stored as `books.cover_url` (https URLs) and
hotlinked; owner-uploaded local covers are validated PNG/JPEG/WebP files under
`COVERS_DIR` (`data/covers`, max 2 MB) stored via `/api/books/{id}/cover` and
served at `/api/covers/<filename>` (ADR 0016). Provider cover bytes are not
auto-cached yet.

Reverse title/author lookup (`GET /api/lookup?title=&author=`) shares the same
provider safety rules but is live/uncached: Open Library search first, Google
Books fallback, at most five normalized candidates, title required (422 if
blank), 502 only when both providers fail. See
`docs/decisions/0008-reverse-title-author-lookup.md`.

## 5.3 Reading tracker & Goodreads import notes

- `PATCH /api/books/{id}/reading` updates the selected profile's reading entry
  (status `want_to_read|reading|read|on_hold|dropped`, rating 1–5,
  review/private notes, dates, pages, copies, read count, custom shelves) and
  returns the updated BookRead.
- `GET /api/books?reading_status=want_to_read|reading|read|on_hold|dropped`
  filters the library by the active profile's reading entry.
### Goodreads import & local profiles

- Goodreads export: My Books → Import and Export → Export Library. Upload the CSV
  at `/import` (or `POST /api/import/goodreads` multipart); preview is the
  default (`dry_run=true`), and confirmation sends `dry_run=false`. Files are
  capped at 5 MB; new books use the selected default Dewey division/collection.
  Re-import matches Goodreads ID → ISBN → title+author and never duplicates.
- Download a Goodreads-compatible CSV of the active profile from the `/import`
  page (or `GET /api/export/goodreads?profile_id=2`) with 23 standard columns:
  ratings (0 when unrated), `YYYY/MM/DD` dates, shelves/positions, review,
  private notes, read count, owned copies. Goodreads has only three exclusive
  shelves, so On hold/Dropped export as `to-read`; the ZIP backup remains the
  lossless copy of all five statuses. Exporting and re-importing into another
  profile round-trips read/rating/review/notes/dates/shelves.
- Imports write status/rating/review/dates/shelves to the active profile
  (`profile_id` query parameter); new books still get a default `want_to_read`
  entry for every profile so profile switching shows the full checklist.
- `GET /api/profiles`, `POST /api/profiles` `{name}`, `PATCH
  /api/profiles/{id}` `{name}`, and `DELETE /api/profiles/{id}` manage local
  profiles. Duplicate names are rejected ignoring case (422); deleting the
  default profile returns 409. M4 added no migration because M3's
  `0004_reading_tracker` already created profiles/shelves/reading entries.
  See `docs/decisions/0009-local-profiles.md`.

### MAL-style reading lists (M4.6+)

Reading statuses are MAL-like and stored per profile: `want_to_read`
("Want to read" / planning), `reading` ("Currently reading"), `read`
("Completed"; stored value kept), `on_hold` ("On hold") and `dropped`
("Dropped"). On the main dashboard, the compact **List** dropdown filters the
library/wheel by status and is remembered per profile in
`localStorage` (`bookshelf.libraryStatus.<profileId>`); each list row's
**Status** select saves immediately with `PATCH
/api/books/{id}/reading?profile_id=...` and refreshes a filtered list when
needed. Error shows in an inline alert. Migration `0005_reading_statuses`
updates the DB CHECK constraint (tested upgrade preserving existing rows); see
`docs/decisions/0012-mal-reading-lists.md`.

## 6. Verification expectations

Before saying a backend task is done, run from the repo root:

```powershell
ruff check .
ruff format --check .
pytest
```

Before saying a frontend task is done, run from `frontend/`:

```powershell
npm run lint
npm run typecheck
npm run test
npm run build
```

For changes that affect the dev wiring, also smoke-test the proxy: run the
backend on port 8000 and `npm run dev`, then verify a request to
`http://127.0.0.1:5173/api/dewey` reaches the API. The GitHub CI workflow runs
both gates (the frontend job runs automatically now that `frontend/` is tracked).

Never report a check as passing unless you ran it. If something cannot run in
the current environment, say why and record it in the PR/handoff.

## 7. Troubleshooting

- **`No module named app`** — run `uvicorn app.main:app --reload` from the repo
  root (the folder containing `app/`), not from inside `app/`.
- **Database seems empty / wrong file** — check `DATABASE_URL` and the current
  working directory; remove the ignored local DB only if it is test data.
- **Foreign key test fails** — SQLite enforces foreign keys per connection; the
  hook in `app/database.py` must run `PRAGMA foreign_keys = ON`.
- **PowerShell blocks `Activate.ps1`** — run
  `Set-ExecutionPolicy -Scope Process Bypass` for the session, or call
  `.\venv\Scripts\python.exe` directly.
- **Frontend can't reach the API / sees HTML 404 from Vite** — ensure the
  backend runs on port 8000, `frontend/vite.config.ts` is the only Vite config
  file (no `vite.config.js`), and you started Vite with `npm run dev` from
  `frontend/`.
- **Deep link refresh 404 in production** — the server must serve
  `frontend/dist/index.html` for non-`/api` paths; plain static hosting without
  SPA fallback only works from `/`.
- **TypeScript errors about missing React types** — run `npm install` in
  `frontend/` (dependencies are not shared with Python).
- **Port already in use** — stop the other dev server or pass a different
  `--port` to Vite; the backend port can be changed with `--port`, but update
  the proxy target in `vite.config.ts` if you do.
