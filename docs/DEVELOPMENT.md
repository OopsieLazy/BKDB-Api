# Development guide

A beginner-friendly handbook for running, changing, and verifying Bookshelf.

## 1. Toolchain

| Tool | Minimum | Notes |
| --- | --- | --- |
| Python | 3.11+ (verified 3.14) | Backend, tests, migration script |
| pip / venv | bundled with Python | Local virtual environment |
| Node.js | 20.19+ | Frontend work from M2 (verified 20.20) |
| npm | 10+ | Frontend dependencies |
| Git | recent | Conventional Commits + PR flow |
| ruff | installed from `requirements-dev.txt` | Lint + format |
| pytest | installed from `requirements-dev.txt` | Tests |

## 2. First-time setup

From the repository root:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
```

Linux/macOS activation: `source venv/bin/activate`.

Copy `.env.example` to `.env` only if you want to change defaults (`.env` is
ignored by git).

## 3. Everyday commands

| Command | What it does |
| --- | --- |
| `uvicorn app.main:app --reload` | Start the API at <http://127.0.0.1:8000> with auto-reload |
| `ruff check .` | Lint Python |
| `ruff format --check .` | Verify formatting (use `ruff format .` to apply) |
| `pytest` | Run all backend tests (fresh temp DB per test) |
| `python scripts/migrate_legacy_db.py old.db --output bookshelf.db` | One-time import from the original single-file DB schema |
| `cd frontend && npm install` | Install frontend deps (M2+) |
| `cd frontend && npm run dev` | Vite dev server (proxies `/api` to the backend) |
| `cd frontend && npm run lint && npm run typecheck && npm run test && npm run build` | Frontend gate (M2+) |

Open <http://127.0.0.1:8000/docs> for Swagger UI, or `/redoc` for ReDoc.

## 4. Environment variables

Read in `app/config.py` via pydantic-settings (`.env` supported):

| Variable | Default | Meaning |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./bookshelf.db` | SQLAlchemy database URL. The SQLite file is local-only and ignored by git. |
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
- Tests: each test uses a throwaway temporary SQLite file; your real database
  is never touched.
- Covers/images: `book_images.image_path` stores a path or URL, never bytes in
  SQLite (image upload/cache arrives in M5).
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

## 6. Troubleshooting

- **`No module named app`** — run `uvicorn app.main:app --reload` from the repo
  root (the folder containing `app/`), not from inside `app/`.
- **Database seems empty / wrong file** — check `DATABASE_URL` and the current
  working directory; remove the ignored local DB only if it is test data.
- **Foreign key test fails** — SQLite enforces foreign keys per connection; the
  hook in `app/database.py` must run `PRAGMA foreign_keys = ON`.
- **PowerShell blocks `Activate.ps1`** — run
  `Set-ExecutionPolicy -Scope Process Bypass` for the session, or call
  `.\venv\Scripts\python.exe` directly.
- **Frontend can't reach API** — ensure the backend runs on port 8000 and the
  Vite proxy in `frontend/vite.config.*` forwards `/api` there.

## 7. Verification expectations

Before saying a backend task is done, run:

```powershell
ruff check .
ruff format --check .
pytest
```

Never report a check as passing unless you ran it. If something cannot run in
the current environment, say why and record it in the PR/handoff.
