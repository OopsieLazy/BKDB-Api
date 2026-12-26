# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project uses [Semantic Versioning](https://semver.org/) once it ships
versioned releases.

## [Unreleased]

### Added

- Goodreads CSV export (M5.5): `GET /api/export/goodreads?profile_id=`
  downloads the active profile’s books, ratings, reviews, private notes,
  dates, shelves, read count, and owned copies as UTF-8 Goodreads Export
  Library CSV (23 standard columns, BOM for spreadsheets); Import page gets a
  **Download Goodreads CSV** link and notes that On hold/Dropped export as
  `to-read`; round-trip covered through the Goodreads importer.
- Backup/restore (M5.4): `GET /api/backup` ZIP with consistent SQLite online
  snapshot, `manifest.json` (`bookshelf-backup/1`, revision/counts/covers), and
  referenced local cover files; ProfilesPage **Download backup (ZIP)** link;
  `scripts/restore_backup.py` offline validated restore with path/size/SQLite
  checks, overwrite refusal unless `--force`, pre-restore safety copies, JSON
  report. ADR 0017.
- Local cover uploads (M5.3): configurable `COVERS_DIR` (default `data/covers`,
  git-ignored); `POST /api/books/{id}/cover` validates PNG/JPEG/WebP by magic
  bytes + 2 MB cap, stores generated filenames, sets `/api/covers/...` URL and
  removes replaced local files; `DELETE /api/books/{id}/cover` clears/deletes
  local file; `GET /api/covers/{filename}` serves safe files with immutable
  caching; BookDetail gets upload/remove cover controls with error handling.
  ADR 0016.
- Shared library tags (M5.2): migration `0007_tags` adds `tags`/`book_tags`;
  books accept/replace `tags` (trim, case-insensitive dedupe, max 40 chars/30
  tags), return `tags`, search & `?tag=` filter case-insensitively; `GET
  /api/tags` lists used tags; Add/Edit form Tags input, Detail Tags, library
  Tag filter. ADR 0015.
- Home location tracking (M5.1): migration `0006_home_location` adds nullable
  `books.home_room`/`home_shelf`/`home_box` (whitespace-normalized, max 80,
  searchable via library search); Add/Edit form gains optional **Home
  location** fieldset (3 inputs), BookDetail shows a **Home location**
  summary (`room · shelf · box`). ADR 0014.
- True list view (M4.7): third library mode `List | True list | Wheel` renders
  text-only slim bordered boxes (title + author link + compact status select,
  no covers/placeholders/synopsis/counters) on the existing paginated library
  query/filters/Load more; ADR 0013.
- MAL-style reading lists (M4.6): migration `0005_reading_statuses` expands
  reading statuses to `want_to_read` (Want to read), `reading` (Currently
  reading), `read` (Completed; stored value kept for compatibility), `on_hold`
  (On hold) and `dropped` (Dropped). Main dashboard gets a compact **List**
  dropdown (All books + five statuses, remembered per profile in
  `localStorage`) replacing the wide toolbar field, plus a quick status select
  on every catalogue row that persists through `PATCH reading` for the active
  profile; filters and detail labels updated. ADR 0012.
- Project foundation: contributor guide, coding-style guide, architecture
  notes, roadmap, ADR template and first ADR, PR template, CI workflow, editor
  config, and local-only AI operating rules/skills.
- Industry-standard FastAPI backend layout (`app/`) with SQLAlchemy models,
  Pydantic schemas, CRUD functions, routers, corrected Dewey seed data, pytest
  coverage, and a one-time legacy `bookshelf.db` migration script.
- React 19 + Vite + strict TypeScript frontend in `frontend/`: typed API
  client with FastAPI error parsing, library list/search/author/Dewey filters,
  "Load more" pagination, Add/Edit form with validation, book detail panel,
  confirmed delete, loading/empty/error/retry states, plain design-token CSS,
  and Vitest/Testing Library tests.
- ISBN lookup and covers (M2.5): Alembic migrations (baseline + ISBN/cover/
  cache), ISBN-10/13 validation and normalization, `GET /api/isbn/{isbn}`
  using Open Library with Google Books fallback and a 30-day SQLite cache,
  books store ISBNs/publisher/page count/cover URL, ISBN search, Add/Edit form
  ISBN prefill + cover preview, cover thumbnails in a flatter list view, and
  single-radius CSS token. ADR 0003.

- Routed book pages (M2.6): `/books/new`, `/books/:id`, `/books/:id/edit`,
  not-found page, typed History API router and semantic `AppLink` anchors,
  browser back/forward support, cache-first `useBook` deep-link fetching with
  retry, cover `onError` fallbacks, and removal of the right-hand panel. ADR
  0004.

- Shelving collections & call numbers (M2.7): migration `0003_shelving`,
  `books.dewey_number` (strict DDC number validated against its division),
  `books.collection` (`Fiction`, `YA Fiction`, `Non-Fiction`, `Reference`),
  `books.call_number` (`FIC SHU`, `YA SHU`), collection filter, widened
  search, BookForm fields + editable shelf-code suggestion, list summary and
  detail display. ADR 0005.

- Reading tracker & Goodreads import (M3): migration `0004_reading_tracker`
  adds profiles, shelves, reading entries and join table, plus
  `books.goodreads_book_id` with default-profile backfill; `PATCH
  /api/books/{id}/reading` for status/rating/review/private notes/dates/
  progress/owned copies/read count/shelves; `GET /api/books?reading_status=`;
  `POST /api/import/goodreads` multipart CSV preview/import with idempotent
  matching, ISBN normalization, shelves and row-level error/warning report;
  new ReadingPage `/books/:id/reading`, ImportPage `/import`, library status
  filter and reading summaries. ADR 0006.

- Kiosk wheel selector (M3.5): library List | Wheel toggle, circular
  wrap-around 3D cover wheel with drag/inertia/snap, keyboard/Previous/Next/Open
  controls, live selected-book panel, cover fallback, all filtered books up to
  200 in wheel mode; no new dependency. ADR 0007.

- Reverse title/author lookup (M3.6): `GET /api/lookup?title=&author=` returns
  up to five matching editions from Open Library search with Google Books
  fallback (normalized ISBNs, cover URLs, year/publisher/pages); Add/Edit form
  **Find editions for cover & ISBN** shows candidate editions with cover
  fallback and prefills fields/cover/ISBN for explicit review and save. ADR
  0008.

- Local profiles (M4): `profiles` CRUD (`/api/profiles`) with default profile
  protected from deletion, case-insensitive unique names, and cascade delete
  limited to the profile's reading data; `profile_id` query scoping (default
  1) on books list/detail/create/update, reading updates, and Goodreads
  import; profile-aware `BookRead` serialization, backfilled entries, scoped
  status filters; header Profile switcher persisted in localStorage and
  `/profiles` management page with create/switch/rename/delete flows. ADR
  0009.

### Changed

- Reading status label `Read` is now shown as `Completed` (stored value stays
  `read`); list rows show the status dropdown instead of a duplicate summary
  tag. Goodreads CSV import continues mapping its three exclusive shelves.
- M4.5 owner feedback (ADR 0011): removed all border rounding for square edges
  everywhere (including brand mark); enlarged covers across the catalogue
  list (6×9rem desktop), detail hero (11×16.5rem), wheel cards (up to 19rem on
  a 35rem spotlight stage) and forms; added `sharpCoverUrl` display helper to
  upgrade Open Library S/M→L and Google Books http/zoom=1|2 thumbnails to
  https/zoom=3 without changing stored URLs.
- UI overhaul (M4.5): editorial reading-room visual system across the app —
  parchment/forest/gold palette, serif display hierarchy, full-width sticky
  header with centered column and mobile static header, skip link +
  `aria-current` header states, flat numbered catalogue list with cover print
  shadows/reading tags, ledger toolbar (5→2→1 columns), dark spotlight kiosk
  stage with cream poster cards and gold-rimmed center, detail hero/ledger/
  reading band, top-ruled panels and gold-left callout blocks for
  forms/import/profiles; ADR 0010.
- Visual polish (M3.6): tighter 4px `--radius` token and flatter shadows
  (less bubbly), flat wheel stage, wider poster-like wheel cards with 4/5
  covers and responsive spacing; wheel snap animation now uses rAF frame
  timestamps consistently.

- Frontend toolchain now requires Node **22.22.2+** (`.nvmrc` `22`, package
  engines) after the Dependabot Vitest 5/jsdom 31 update.

- Replaced the original single-file API with the `app/` package while keeping
  the original `bookshelf.db` untouched (migrated to the new schema on demand).
- Replaced the default Vite JavaScript counter scaffold with the Bookshelf
  library UI and a dev `/api` proxy to the FastAPI backend (ADR 0002).
- Replaced rounded per-book cards with a flat cover-thumbnail list and one
  consistent `--radius` token; lookup errors, loading, and provider source are
  shown in the form (M2.5 UI direction).

### Removed

- Untracked local-only artifacts from git (`__pycache__/`, `.idea/`,
  `bookshelf.db`) and unrelated research PDFs; all remain on disk locally.
