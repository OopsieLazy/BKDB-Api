# Bookshelf (BKDB-Api)

A local-first home library database and API, built around the Dewey Decimal
Classification, with a React frontend planned to turn it into a personal
Goodreads replacement.

## What this project is

- **Dewey Decimal home library tracker** — organize books by DDC class,
  division, and (later) section/full call number, with shelf/location details.
- **Reading tracker** — read/not-read checklist, reading status, ratings,
  reviews, shelves/tags, and reading dates.
- **Goodreads companion** — import your Goodreads library export (CSV) and
  display cover art and book metadata looked up by ISBN.

## Status

Milestone 0 (foundation) and Milestone 1 (industry-standard backend refactor
with tests and legacy database migration) are the current foundation. The React
frontend and feature milestones are tracked in [`docs/ROADMAP.md`](docs/ROADMAP.md).

See [`CHANGELOG.md`](CHANGELOG.md) for what has shipped in the working tree.

## Quick start

Requires Python 3.11+ (verified with Python 3.14) and Node.js 20+ for the
frontend work later.

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/docs> to try the API endpoints.

Run the automated checks:

```powershell
ruff check .
ruff format --check .
pytest
```

To migrate an old single-file `bookshelf.db` (from the original `main.py`) into
the new schema without touching the original file:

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
