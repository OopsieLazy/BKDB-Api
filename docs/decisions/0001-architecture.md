# ADR 0001 — Local-first bookshelf API architecture

- **Status:** Accepted
- **Date:** 2026-12-21
- **Deciders:** Owner, Agent
- **Related:** M0/M1 roadmap, `Bookshelf API explained.html` review, PR 1/PR 2

## Context

The original project was a single `main.py` with raw `sqlite3` behind FastAPI.
Its domain model (Dewey hierarchy, separate authors/images, parameterized
queries) was sound, but the HTTP/data layer had confirmed bugs: writes over GET,
invalid `/add/{...}` path syntax, no request validation, every handler named
`root`, foreign keys declared but not enforced, row tuples instead of keyed JSON,
missing books returning `200 []`, and wrong 200s Dewey labels. The owner wants
to keep the original coding voice and roadmap while adopting industry standards,
a React frontend, Dewey tracking, ISBN metadata/covers, and eventual Goodreads
replacement features (reading tracker + CSV port + accounts).

## Decision

Rebuild the backend as a modular FastAPI application under `app/` using
SQLAlchemy 2.x ORM (SQLite), Pydantic v2 input/output schemas, HTTP-only
routers, an HTTP-free `crud.py`, typed settings (`pydantic-settings`), an
idempotent seed module, and pytest coverage. Enforce SQLite foreign keys on
every connection. Keep a one-time `scripts/migrate_legacy_db.py` importer for
the existing single-file database (original untouched). Build the frontend as
React 19 + Vite + strict TypeScript + plain CSS design tokens (M2+). Keep the
app local-first: SQLite file on owner hardware, no required cloud services.

For future schema changes (ISBN fields, reading tracker, accounts), introduce
Alembic migrations before the first schema-altering feature and record feature
decisions in ADRs (ISBN providers, Goodreads CSV mapping, accounts/profiles).
Goodreads integration uses the supported library CSV export because the public
API is retired. ISBN metadata uses server-side Open Library lookup first with
Google Books fallback, cached in SQLite.

## Options considered

| Option | Pros | Cons | Why not chosen |
| --- | --- | --- | --- |
| Keep single-file raw `sqlite3` | Smallest change; preserves old table names with no migration | No migrations/ORM; mounting bug surface; harder to grow ISBN/reading/accounts features; weak validation | The explainer's industry version is the requested standard and scales better |
| SQLAlchemy + modular `app/` + migrate data | Clear layers, typed schemas, FK enforcement, testability, future Alembic path, legacy data preserved | One-time migration script needed; table names change | Chosen |
| Full rewrite to Postgres/other framework | Stronger concurrency | Requires server service, hurts local-first simplicity | SQLite is enough for a personal library; SQLAlchemy keeps a later switch possible |

## Consequences

- **Positive:** parameter validation and clear HTTP semantics; database
  constraints actually enforced; testable CRUD without HTTP; existing data
  recoverable without touching the original DB; clean path to ISBN, reading
  tracker, accounts, and Alembic.
- **Negative / trade-offs:** old `main.py` route paths (`/books`, `/dewie`,
  `/add/...`, `/delete/...`) are replaced by `/api/...` REST routes; the legacy
  database uses new table names after migration; SQLAlchemy adds a dependency.
- **Follow-ups / owners:** M2 frontend in TypeScript; M2.5 ISBN provider ADR;
  M3 reading schema + Alembic + Goodreads CSV mapping ADR; M4 accounts ADR;
  M5 Dewey licensing/seed note and cover storage.
- **Revisit when:** the app needs multi-user/concurrent writes beyond SQLite,
  or a feature requires a fundamentally different persistence layer.

## Verification

- `ruff check .`, `ruff format --check .`, `pytest` pass.
- Tests cover REST CRUD/status codes, validation, case-insensitive author
  reuse, duplicate titles, FK rejection, Dewey seed/200s labels, seed-once,
  CORS, and legacy migration.
- README/DEVELOPMENT commands start the app from the repository root and the
  Swagger docs show the new `/api` routes.
