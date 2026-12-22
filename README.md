# Bookshelf (BKDB-Api)

A local-first home library database and API, built around the Dewey Decimal
Classification, with a React frontend designed to grow into a personal
Goodreads replacement.

## What this project is

- **Dewey Decimal home library tracker** — organize books by DDC class and
  division (full call number, sections, and shelf/location in M5).
- **Reading tracker** — read/not-read checklist, reading status, ratings,
  reviews, shelves/tags, and reading dates (M3).
- **Goodreads companion** — look up metadata and covers by ISBN (M2.5) and
  import your Goodreads library export CSV (M3).
- **Local-first & private** — SQLite file on your own hardware; no telemetry,
  no required cloud services.

## Status

- **M0 Foundation** — Done.
- **M1 Backend industry refactor** — Done (modular FastAPI + SQLAlchemy 2 +
  Pydantic, corrected Dewey seed, SQLite foreign keys, 21 pytest tests, legacy
  DB migration script).
- **M2 React frontend foundation** — Done (React 19 + Vite + strict TypeScript
  + plain CSS, library list/search/filter, Load more pagination, Add/Edit form,
  detail panel, confirmed delete, 18 tests).
- **M2.5 ISBN lookup & covers** — next approved milestone.

Roadmap and feature status: [`docs/ROADMAP.md`](docs/ROADMAP.md). Changes:
[`CHANGELOG.md`](CHANGELOG.md).

## Quick start

Requires Python 3.11+ (verified with Python 3.14) and Node.js 20+ (verified
with Node 20.20.2) for the frontend.

### Backend

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/docs> to try the API endpoints.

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
