# ADR 0014 — Home location fields (room / shelf / box)

- **Status:** Accepted
- **Date:** 2026-12-24
- **Deciders:** Owner, Agent
- **Related:** ADR 0005 shelving/call numbers, M5 library organization

## Context

M5 finishes durable library data before the UI rebuild. The catalogue already
tracks Dewey number, local collection, and shelf call code, but not where the
physical copy actually lives at home. Owner/roadmap called for home
location/shelf/box tracking.

## Decision

Add three optional free-text location fields to canonical `books` (shared
across profiles, like other book metadata):

- `books.home_room`, `books.home_shelf`, `books.home_box` — nullable
  `String(80)` columns, added by forward-only migration `0006_home_location`
  (downgrade batch-drops the columns).
- API `BookCreate`/`BookUpdate`/`BookRead` expose `home_room`, `home_shelf`,
  `home_box`; schema validators collapse whitespace, treat blank as `null`,
  and reject >80 chars (422). Book PATCH uses existing partial-update/null-clear
  semantics.
- Book search (`GET /api/books?search=`) also matches the three fields so
  "living room" / "box a" finds books.
- Frontend Book/BookInput types include fields; Add/Edit `BookForm` has an
  optional **Home location** fieldset with room / shelf / box inputs
  (3-column row on desktop, stacked on phones). Book detail shows a compact
  **Home location** entry formatted as `room · shelf · box` via
  `homeLocationSummary` helper; omitted parts are skipped.
- No new dependencies; no auth/profile scoping for location (physical book is
  shared library metadata).

## Options considered

| Option | Pros | Cons | Why not chosen |
| --- | --- | --- | --- |
| Three optional fields on books (chosen) | Simple, searchable, structured enough; no migration complexity | Three fields rather than arbitrary nested locations | Chosen |
| Single free-text `location` field | Simplest | Harder to search/filter pieces; less clear | Rejected |
| Normalized locations table | Supports multiple locations/copies per book | Overkill before UI rebuild; copy/location semantics not finalized | Deferred to multiple-copies follow-up |

## Consequences

- **Positive:** owner can record and search where each physical book lives;
  location appears on detail/edit; existing rows unaffected (null fields);
  migration test proves 0005→0006 preservation; no dependency/UI rebuild
  coupling.
- **Negative / trade-offs:** free-text can drift (no suggestion list yet);
  owned copies still per-profile reading data rather than per-location copy
  rows; label length capped at 80.
- **Follow-ups:** location filter/facets and normalization suggestions in
  later M5/M6; multiple physical copies/location rows if needed.

## Verification

- Backend: **77 tests passed** (home location CRUD/search/validation + 0006
  migration upgrade test); ruff check/format clean; temp DB Alembic
  `upgrade head` + `check` clean at `0006_home_location`; `pip_audit` clean.
- Frontend: **8 files, 59 tests passed** (homeLocationSummary helper + Add
  form/detail App test); lint/typecheck clean; build
  `index-DfSFmspi.js` 277.35 kB (82.87 kB gzip),
  `index-BaUzarFG.css` 29.21 kB (6.71 kB gzip), HTML 0.38 kB gzip; `npm audit`
  clean.
- Browser smoke at 449×528: `/books/new` shows Home location fieldset with 3
  inputs (391×44px each, stacked), no horizontal overflow, console warnings
  empty; `test-library.db` auto-upgraded to `0006_home_location` with 7 books
  intact and home fields present in API responses.
