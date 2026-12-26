# Bookshelf (BKDB-Api)

A local-first home library database and API, built around the Dewey Decimal
Classification, with a React frontend designed to grow into a personal
Goodreads replacement.

## What this project is

- **Dewey Decimal home library tracker** — organize books by DDC class and
  division (full call number, sections, and shelf/location in M5).
- **Reading tracker** — read/not-read checklist, reading status, ratings,
  reviews, shelves/tags, reading dates, and MAL-style status lists (Want to
  read, Currently reading, Completed, On hold, Dropped) with quick status
  selects on the main dashboard (M3/M4.6).
- **ISBN metadata & covers** — look up Open Library / Google Books by ISBN to
  prefill title, author, date, publisher, pages, synopsis, and cover (M2.5), or
  search by title + author to pick matching editions with ISBNs/covers (M3.6).
- **Goodreads companion** — import your Goodreads library export CSV and
  download a Goodreads-compatible CSV of the active profile (M3/M5.5).
- **Multiple local profiles** — shared book catalogue with per-profile
  reading status, ratings, reviews, shelves, and notes (M4); local names with
  no passwords for private localhost use.
- **Local-first & private** — SQLite file on your own hardware; no telemetry,
  no required cloud services. Shared library tags, home location, local cover
  uploads, and ZIP backups (DB + covers) with an offline restore script.

## Status

- **M0 Foundation** — Done.
- **M1 Backend industry refactor** — Done (modular FastAPI + SQLAlchemy 2 +
  Pydantic, corrected Dewey seed, SQLite foreign keys, 21 pytest tests, legacy
  DB migration script).
- **M2 React frontend foundation** — Done (React 19 + Vite + strict TypeScript
  + plain CSS, library search/filter, Load more pagination, Add/Edit form,
  detail panel, confirmed delete).
- **M2.5 ISBN lookup & covers** — Done (Alembic migrations, ISBN
  normalization, Open Library → Google Books lookup with 30-day SQLite cache,
  cover display/prefill, flat cover-thumbnail list UI, single radius token).
- **M2.6 UI refinement & routed book pages** — Done (separate `/books/:id`,
  `/books/new`, `/books/:id/edit` pages, History API routing/back-forward,
  deep-link loading with retry, cover fallbacks, 39 backend + 26 frontend
  tests).
- **M2.7 Shelving collections & call numbers** — Done (strict DDC number such
  as `813.6`, collection such as `YA Fiction`, shelf code such as `YA SHU` /
  `FIC SHU`, suggestion helper, collection filter/search; 49 backend + 30
  frontend tests).
- **M3 Reading tracker & Goodreads CSV port** — Done (profiles/shelves reading
  entries, status/rating/review/dates/progress/owned copies, `/books/:id/reading`
  editor, `/import` Goodreads preview + idempotent CSV import, reading status
  filter; 63 backend + 36 frontend tests).
- **M3.5 Kiosk wheel selector** — Done (library List | Wheel toggle;
  wrap-around 3D cover ring with drag/inertia/snap, keyboard/buttons, center
  select/open, all filtered books up to 200; 42 frontend tests).
- **M3.6 Title/author reverse lookup + visual polish** — Done (Open Library
  search → Google Books fallback for matching editions/ISBNs/covers in Add/Edit,
  sharper 4px radius, wider poster wheel covers; 68 backend + 45 frontend
  tests).
- **M4 Local profiles & reading isolation** — Done (local profiles without
  passwords for loopback use, header switcher + `/profiles` page, per-profile
  reading entries/shelves, shared catalogue, `profile_id` API scoping,
  Goodreads import target profile; 72 backend + 49 frontend tests).
- **M4.5 UI overhaul** — Done (editorial reading-room visual system across all
  pages: parchment/forest/gold palette, sticky header + skip link, numbered
  flat catalogue with large covers, dark spotlight wheel with large poster
  cards, ledger detail/form styling, square edges everywhere and sharper
  provider cover URLs; 54 frontend tests, browser smoke clean; owner desktop
  visual review still welcome). ADR 0010/0011.
- **M4.6 MAL-style reading lists** — Done (five per-profile statuses: Want to
  read, Currently reading, Completed, On hold, Dropped; compact List dropdown
  on the main dashboard, quick status select per book row, migration 0005,
  remembered per profile; 74 backend + 56 frontend tests). ADR 0012.
- **M4.7 True list view** — Done (third library view: text-only slim boxes
  with title, author, and status select, no covers; alongside List and Wheel;
  57 frontend tests). ADR 0013.
- **M5 Library organization & data completeness** — **In progress** (M5.1 home
  location, M5.2 shared tags, M5.3 local cover uploads, M5.4 backup/restore
  archive, M5.5 Goodreads CSV export done; remaining: optional Dewey
  sections/multiple copies, tag cleanup).
- **M6 UI rebuild & UX polish** — approved next major phase after skeleton
  data is complete; expected longest phase (full frontend rebuild/design system,
  every screen/flow, responsive/a11y, real-browser E2E/visual/axe checks).
- **M7 Release hardening, hosting & ops** — approved after M6: final audits,
  backup/restore runbook, auth ADR before LAN exposure, station-PC LAN hosting
  (always-on PC target), release checklist/tag, finalized docs.

Roadmap and feature status: [`docs/ROADMAP.md`](docs/ROADMAP.md). Changes:
[`CHANGELOG.md`](CHANGELOG.md).

## Quick start

Requires Python 3.11+ (verified with Python 3.14) and Node.js **22.22.2+**
(verified with Node 22.24.0; `.nvmrc` pins major 22) for the frontend.

### Backend

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Startup runs Alembic migrations automatically (fresh or pre-Alembic M1
databases) and seeds Dewey data if empty. Open <http://127.0.0.1:8000/docs> to
try the API endpoints, including `GET /api/isbn/{isbn}`.

### Frontend

Keep the backend running, then in another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. Vite proxies `/api` to `http://127.0.0.1:8000`
(configured in `frontend/vite.config.ts`).

### Checks

```powershell
# Backend (repo root, venv active)
ruff check .
ruff format --check .
pytest

# Frontend
cd frontend
npm run lint
npm run typecheck
npm run test
npm run build
```

### Migrating an old database

To move an original single-file `bookshelf.db` into the new schema without
touching the original file:

```powershell
python scripts/migrate_legacy_db.py path\to\bookshelf.db --output bookshelf.db
```

More detail: [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md).

## Project docs

- [`CONTRIBUTING.md`](CONTRIBUTING.md) — git/PR workflow, coding standards, human maintenance
- [`docs/STYLE.md`](docs/STYLE.md) — coding style and project voice
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — system design, data flow, boundaries
- [`docs/ROADMAP.md`](docs/ROADMAP.md) — approved milestones and exit criteria
- [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md) — setup, commands, troubleshooting
- [`docs/decisions/`](docs/decisions/) — architecture decision records (ADRs)
- [`docs/reviews/`](docs/reviews/) — dated senior-developer review notes

## License

[MIT](LICENSE)
