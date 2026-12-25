# Senior-developer review — MAL-style reading lists + dashboard quick status

- **Date:** 2026-12-24
- **Scope:** Owner request that want-to-read/completed/planning/currently
  reading/etc. act like MyAnimeList: five MAL-like statuses, compact List
  dropdown on the main dashboard, per-row quick status select, per-profile
  persistence, migration `0005_reading_statuses`, docs/ADR 0012.
- **Verdict:** **Approved.** Status model and quick controls are cohesive,
  backwards-compatible for stored `read`/Goodreads data, and per-profile
  persistence uses the existing reading-entry contract.

## Findings / resolutions

| Area | Finding/risk | Resolution |
| --- | --- | --- |
| Status model | Only 3 statuses were allowed by DB CHECK/schema; owner asked for MAL-like on-hold/dropped/etc. | Added `on_hold` ("On hold") and `dropped` ("Dropped"); relabeled `read` as "Completed" while keeping stored values and Goodreads import compatibility. Shared five-value set across model constraint, Pydantic `READING_STATUSES`/Literal, books filter validation, TS union and UI options. |
| Migration safety | SQLite cannot alter CHECK constraints in place; existing reading rows/foreign keys/indexes must survive. | `0005_reading_statuses` uses Alembic batch recreate (`recreate="always"`) to drop/recreate `ck_reading_entries_status`; downgrade normalizes new statuses to `want_to_read` first. Added automated upgrade test that builds 0004 DB, inserts a reading row, upgrades head, verifies row preserved, new statuses accepted, invalid status rejected. Manual temp upgrade verified too. |
| Main dashboard list | Owner wanted a compact dropdown on main dash to view a status list; old full-width "Reading status" field in toolbar was bulky. | Removed toolbar field; added compact `List` select in `section-controls` (All books + five statuses). Selecting filters `GET /api/books?reading_status=...&profile_id=...`; choice persisted per profile in `localStorage` key `bookshelf.libraryStatus.<profileId>`, validated with `isReadingStatus`. |
| Main dash quick status | Status editing was buried on reading page; owner asked selectable from main dash. | Each list row now has compact status `<select>` outside the book anchor (avoids nested interactive elements), labelled `Status for <title>`, calls `PATCH reading?profile_id=` via `updateReading`, updates row locally (or refetches when a status list is active so moved books/pagination stay correct), disables while saving, surfaces errors in alert banner. Wheel mode still uses compact List dropdown; no inline edit there. |
| Per-account memory | Owner expects statuses remembered per account. | Reading status/review/etc. already stored in SQLite `reading_entries` keyed by `(profile_id, book_id)`, so changes persist per active local profile across reloads/restart/devices. List filter choice remembered per profile in browser storage (convenience only, documented). |
| Semantics/a11y | Removing duplicate summary tag changes row content; testing labels/role must stay clear. | Row select itself communicates status; unique `aria-label` per book; visible `Status` label; native select keyboard/focus; error `role=alert`; detail reading summary uses "Completed · rating"; tests updated. |
| Compatibility | Existing clients/data send `read`, `want_to_read`, `reading`; Goodreads CSV only has 3 exclusive shelves. | Stored values unchanged for existing statuses; Goodreads import untouched; `BookDetail`/`readingSummary` only changed display labels. API filter rejects unknown status with 422. |
| Testing | New statuses + dashboard writes + list memory need coverage. | Backend +2 tests (new status patch/filter, 0005 migration). Frontend +2 App tests (dashboard status update with all five options + exact updateReading call; List dropdown filter call + localStorage key), reading helper assertions, updated old `Read`→`Completed` expectations. Wheel/book/import tests green. |

## Verification evidence

- Backend: `ruff check .` clean; `ruff format --check .` 79 files; `pytest` →
  **74 passed**; `pip_audit -r requirements.txt` clean; temp DB Alembic
  upgrade + `alembic check` → `0005_reading_statuses (head)`, no drift.
- Frontend (Node 22.24.0): `npm run lint` clean; `npm run typecheck` clean;
  `npm run test` → **8 files, 56 tests passed**; `npm run build` →
  `index-rC4v6OIj.js` 275.32 kB (82.48 kB gzip), `index-DbW3dyOi.css` 27.45 kB
  (6.42 kB gzip), HTML 0.62 kB (0.38 kB gzip); `npm audit --omit=dev` → 0
  vulnerabilities.
- Browser smoke (449×528 on dev app): compact List select 148×38px, row status
  select 156×36px, square edges/large covers intact, no horizontal overflow,
  console warnings/errors empty; `test-library.db` auto-upgraded to `0005` with
  7 books intact.
- Startup migration test: 0004 fixture with existing reading row → upgrade 0005
  preserves row, accepts `on_hold`/`dropped`, rejects `finished`.

## Not verified / remaining limits

- Desktop (~1280px) visual layout and row select positioning not
  wide-viewport screenshot-verified (native browser 449×528); owner review
  recommended.
- Browser-selected List filter is per-profile `localStorage`, not synced across
  browsers/devices; actual status data is server-side per profile.
- Goodreads CSV cannot import `on_hold`/`dropped` (not present in its export);
  no per-list counts yet; inline quick status only in list view, not wheel.
- Full axe/Lighthouse/keyboard audit remains M5.
