# ADR 0012 — MAL-style reading lists and dashboard quick status

- **Status:** Accepted
- **Date:** 2026-12-24
- **Deciders:** Owner, Agent
- **Related:** ADR 0006 reading tracker, ADR 0009 local profiles, ADR 0010/0011
  UI, M4.6 owner request

## Context

Owner request after M4.5:

> "The want to read, completed, planning, currently reading, etc. Should work
> and act like my animelist. A simple drop down menu can select (smaller than
> current widget), and view the ones on your list. Meaning those get remembered
> per account. Must be selectable from main dash."

M3/M4 had only `want_to_read`, `reading`, `read` enforced by a database CHECK
constraint, a full-width "Reading status" select inside the bulky filter
toolbar, and status editing only on the book detail/reading pages. Reading
entries are already per profile (`profile_id`), which gives per-account
persistence in SQLite.

## Decision

Add MyAnimeList-style reading lists with two dashboard controls:

### Statuses (5, per profile in SQLite)

| API value | UI label | Notes |
| --- | --- | --- |
| `want_to_read` | Want to read | Existing value; represents planning / plan-to-read |
| `reading` | Currently reading | Existing value |
| `read` | Completed | Existing value (backwards compatible); UI label now matches owner wording |
| `on_hold` | On hold | New, MAL-like paused list |
| `dropped` | Dropped | New, MAL-like did-not-finish list |

- SQLite CHECK constraint updated via forward-only migration
  `0005_reading_statuses` using Alembic batch table recreation (SQLite cannot
  alter CHECK constraints); existing rows are preserved. Downgrade folds
  `on_hold`/`dropped` to `want_to_read` before restoring the old constraint.
- `ReadingStatus` Pydantic Literal, `READING_STATUSES` constant, list filter
  validation, models constraint, TS union, and UI helpers all share the five
  values. Default remains `want_to_read`.
- Goodreads import still maps its three exclusive shelves to the three existing
  values; no CSV field creates the new statuses. No other backend endpoint
  changes; `PATCH /api/books/{id}/reading?profile_id=` is the single write path.

### Main dashboard controls (selectable directly on the library page)

- **Compact list dropdown:** replaces the wide toolbar "Reading status" field
  with a smaller `List` select in the library header controls (`All books`,
  Want to read, Currently reading, Completed, On hold, Dropped). Selecting it
  filters the catalogue/wheel by the active profile's reading status.
- **Per-book status select:** each catalogue list row gets a compact native
  `<select>` (outside the book link to keep HTML/accessibility valid) that
  calls `updateReading(bookId, { status }, profileId)`, updates the row, and
  persists to the active profile. When a status list filter is active, the
  list refetches so moved books leave/enter the list and pagination stays
  correct. Errors show inline in an alert banner; the select is disabled while
  saving.
- **Remembered per account:** status values live in `reading_entries` scoped
  by `profile_id` (server-side, survives restarts/devices). The chosen list
  filter is also remembered per profile in browser storage
  (`bookshelf.libraryStatus.<profileId>`) for convenience.
- Duplicate row summary tag removed (the dropdown now shows status), keeping
  rows clean; reading detail/rating/review still lives on `/books/:id/reading`
  and the detail page (`Completed · rating`).
- Visual language follows square-edge editorial system (ADR 0010/0011): compact
  controls, native selects, same 4px-free sharp look.

## Options considered

| Option | Pros | Cons | Why not chosen |
| --- | --- | --- | --- |
| Five MAL-like statuses + compact dashboard list + row quick select (chosen) | Matches MAL mental model, persists per profile, fast status changes from main dashboard, preserves existing API values | Requires CHECK migration; list/row controls add UI; selected list is browser-local | Chosen |
| Keep only 3 statuses, move existing filter | No migration | Misses on-hold/dropped "etc." and direct main-dash status changing | Too small |
| Arbitrary user-defined statuses | Infinite flexibility | Complex CRUD/ordering/migration, unclear defaults, overkill for local home library | Out of scope |
| Per-profile status sets stored in DB | Fully cross-device remembered list choice | Extra table/API for a browser view preference; status data is already per profile | Not needed |

## Consequences

- **Positive:** owner can curate Plan/Want-to-read, Currently reading,
  Completed, On hold, and Dropped lists just like MAL; status changes take one
  dropdown on the main dashboard and persist to the active local profile; the
  wide toolbar widget is replaced by a compact list selector; existing data and
  `read`/Goodreads imports stay compatible.
- **Negative / trade-offs:** migration 0005 rebuilds `reading_entries` (batch)
  and downgrade collapses new statuses to `want_to_read`; browser-selected list
  filter is per-browser/profile, not synced across devices; native selects are
  compact (~37px) rather than 44px touch targets to satisfy "smaller than
  current widget"; label change `Read` → `Completed` may surprise anyone used
  to M3 wording; on_hold/dropped not mapped from Goodreads CSV yet.
- **Follow-ups:** optional Goodreads shelf→on_hold mapping, counts per list,
  drag/reorder or dedicated list page if needed, cross-device preference store
  with auth, owner desktop visual review.

## Verification

- Backend: **74 tests passed** (new status filter + `0005` migration upgrade
  test); ruff check/format clean; Alembic `upgrade head` + `check` clean on
  temp DB (`0005_reading_statuses` head); `pip_audit` clean.
- Frontend: **8 files, 56 tests passed** (updated status labels; new dashboard
  status-change test and list-filter/persistence test); lint/typecheck clean;
  build `index-rC4v6OIj.js` 275.32 kB (82.48 kB gzip),
  `index-DbW3dyOi.css` 27.45 kB (6.42 kB gzip); `npm audit` clean.
- Browser smoke at 449×528: compact List select 148×38px in header controls,
  row status select 156×36px; no horizontal overflow; zero console warnings.
  `test-library.db` auto-upgraded 0004→0005 with 7 books intact.
