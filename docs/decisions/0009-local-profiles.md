# ADR 0009 — Local profiles and per-profile reading scope

- **Status:** Accepted
- **Date:** 2026-12-23
- **Deciders:** Owner, Agent
- **Related:** ADR 0001 architecture, ADR 0006 reading tracker, M4 roadmap

## Context

M3 added the `profiles`, `shelves`, `reading_entries`, and
`reading_entry_shelves` tables with one migrated default profile (`id=1`,
`Owner`), but the API still read and wrote only that profile's reading entry.
M4 asks for accounts/profiles, per-profile reading isolation, safe boundaries,
and a frontend profile switcher.

Bookshelf is local-first and runs on loopback (`127.0.0.1`) by default. The
owner's home library is shared at the book-catalogue level; reading status,
ratings, reviews, private notes, dates, progress, copies, and custom shelves
are personal. Requiring passwords on a single-user localhost app adds friction
without real protection if anyone with access to the machine/browser can read
the SQLite file anyway. Real authentication only matters once the app is
exposed beyond loopback.

## Decision

Adopt **local profiles without passwords** for M4, with an explicit scope and
documented security boundary.

### Backend

- **Profiles CRUD (`app/routers/profiles.py`):**
  - `GET /api/profiles` lists profiles ordered by id (default first).
  - `POST /api/profiles` creates a profile from `{name}` (201); names are
    trimmed, collapsed whitespace, 1–80 chars, and unique ignoring case.
  - `PATCH /api/profiles/{id}` renames a profile; same validation/uniqueness.
  - `DELETE /api/profiles/{id}` deletes a custom profile (204). The default
    profile (`id=1`) cannot be deleted (409); it can be renamed. Deleting a
    custom profile removes only its reading entries and shelves; books and
    other profiles stay.
- **Profile selection:** reading-aware endpoints accept a `profile_id` query
  parameter defaulting to `1` for backward compatibility:
  - `GET /api/books`, `POST /api/books`, `GET /api/books/{id}`,
    `PATCH /api/books/{id}`
  - `PATCH /api/books/{id}/reading`
  - `POST /api/import/goodreads`
  Unknown profile ids return 404 (`Profile not found`); values below 1 fail
  validation (422). `ProfileId` is a shared FastAPI dependency.
- **Serialization:** `BookRead.from_book(book, profile_id)` keeps the existing
  book response shape while choosing the reading entry for the requested
  profile. `Book.reading` remains a default-profile convenience property only.
- **Consistency/backfill:** creating a profile backfills one `want_to_read`
  entry for every existing book; creating/importing a book creates entries for
  every profile; Goodreads import writes the CSV's reading data to the selected
  profile only; `reading_status` filters use the selected profile. Custom
  shelves are already unique per profile, so two profiles can both have a
  `favorites` shelf.
- **No schema change:** M3 migration `0004_reading_tracker` already provides
  every table/column; M4 adds no Alembic revision.

### Frontend

- `Profile` type and API calls for list/create/rename/delete; every
  profile-aware API call passes `profile_id`.
- Header **Profile** select switches the active profile; the choice is stored
  in `localStorage` (`bookshelf.activeProfileId`) as a convenience, not a
  secret. The id is validated against the server's profile list on load.
- `/profiles` page lists profiles, creates/renames/deletes custom profiles,
  switches profiles, and states the local/no-password model and deletion
  scope. The default profile has no delete button; custom deletes use a
  two-step confirmation.
- Switching profiles clears the session book cache and remounts library/book
  pages with the new profile id so stale reading data is never shown.
- Accessible labels/buttons, text badges (`Active`, `Default`) rather than
  color-only meaning, inline/status errors, and existing 4px design tokens.

## Options considered

| Option | Pros | Cons | Why not chosen |
| --- | --- | --- | --- |
| Local profiles without passwords (chosen) | Zero friction for localhost; fits local-first privacy; no new dependencies; data model already exists | No protection if app is exposed to LAN/internet; anyone at the browser can switch profiles or edit/delete the shared catalogue | Chosen for M4 localhost scope |
| Local profiles + PIN/password | Some separation on shared machine | False sense of security if SQLite/browser accessible; needs hashing/session/reset UX/dependencies | Defer until exposure requires real auth |
| Full accounts (password/session/token) now | Ready for remote/LAN use | Adds auth tables, password hashing, session/CSRF/CORS complexity, account recovery, migration; contradicts loopback default | Needs separate ADR and hosting requirement |

## Consequences

- **Positive:** owner and family can track reading independently on one
  localhost library immediately; catalogue stays canonical and shared; default
  profile and existing clients keep working via `profile_id=1` default; no
  schema or dependency churn; deletion scope is safe for books.
- **Negative / trade-offs:** not an authentication/authorization system.
  Anyone with local browser/API access can switch profiles, rename/delete
  custom profiles, and edit/delete the shared catalogue; profile names and
  reading notes are stored unencrypted in the local SQLite file; a profile
  delete permanently removes that profile's reading entries/shelves (books
  stay); `localStorage` selection is per-browser and not synchronized across
  tabs/devices.
- **Security boundary:** keep the API bound to loopback (`127.0.0.1`) unless
  real auth/reverse-proxy protections are added. Do not expose this build to a
  LAN or the public internet. CORS allowlist remains small. Add a new ADR
  before adding password/session/token auth or any remote access.
- **Follow-ups:** password auth/PIN (only if remote/LAN hosting is approved),
  profile-specific export/backup, optional reading statistics per profile,
  and the planned post-skeleton **M4.5 UI overhaul** to make profile management
  and the rest of the interface visually cohesive.

## Verification

- Backend `tests/test_profiles.py`: CRUD/validation/default protection,
  per-profile reading/shelf isolation and filter scoping, new-book backfill,
  Goodreads import scoped to a profile, invalid profile ids, delete cascade
  leaving books/other profile intact.
- Full backend suite: **72 passed**; ruff check/format clean; Alembic temp DB
  upgrade + `alembic check` clean; `pip_audit` clean.
- Frontend: **49 tests / 7 files** (profile CRUD API client, profile-scoped
  query params, header switcher scoping library requests, `/profiles`
  create/switch/rename/delete flow, router `/profiles`, existing flows);
  lint/typecheck/build/audit clean; build 273.21 KB JS (81.91 KB gzip) /
  16.80 KB CSS (3.99 KB gzip).
