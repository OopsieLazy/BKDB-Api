# Senior-developer review — M3 reading tracker & Goodreads CSV import

- **Date:** 2026-12-23
- **Scope:** migration `0004_reading_tracker`, Profile/Shelf/ReadingEntry
  models + join table, reading schemas/CRUD/API, status filter, Goodreads CSV
  service + multipart preview/import endpoint, frontend ReadingPage/ImportPage/
  detail/library/status filter, Node 22 engine alignment, ADR 0006.
- **Verdict:** **Approved.** Reading tracker and Goodreads port are functional,
  idempotent, validated, and tested; existing books migrate without data loss.

## Findings / resolutions

| Area | Finding/risk | Resolution |
| --- | --- | --- |
| Future accounts | Putting reading fields on `books` would make M4 accounts a schema rewrite. | Added `profiles`/`shelves`/`reading_entries`/join table with default profile 1; `Book.readings` list + `reading` property for default profile; migration backfills every existing book. |
| Validation consistency | Status/rating/progress/shelves could hold invalid values or empty shelves. | Pydantic validators + DB check constraints (status enum, rating 1–5, non-negative pages/copies/read count, max shelves/name length, non-null status/copies/read count); explicit nulls clear optional fields; shelves case-insensitive reuse. |
| Book/reading cache coherence | Frontend cache could show stale reading after update. | `PATCH /api/books/{id}/reading` returns updated `BookRead` with eager-loaded reading/shelves; App replaces cached book and navigates back with notice; tests verify. |
| Import safety | Arbitrary CSV could overwrite books, duplicate on re-import, or blow memory. | Multipart upload capped 5 MB; UTF-8/header validation; dry-run default with explicit confirmation; multi-key matching; fills missing metadata only; per-row validation errors/warnings; row-level rollback; idempotent tests. |
| Import mapping | Goodreads columns have quirks: `="..."` ISBNs, rating 0, multiple shelves including exclusive, invalid dates/numbers, empty owned copies. | ISBN normalization ignores bad values with warnings; rating 0 → null; exclusive shelf maps status and is excluded from custom shelves; date parser supports known formats; bad optional values warn and default safely; required Title/Author skip row with error. |
| Defaults for new imports | Goodreads CSV has no DDC division or local collection. | Import options `division_id` (default 000) + `collection` apply to new books only; validated division; existing books keep their div/collection; documented in UI. |
| Shelves/tags UI | Reading status filter/display and shelf editing needed without clutter. | ReadingPage edits all fields; BookDetail shows summary/shelves/review/link; Library adds Reading status filter and compact row summary; shelves input comma-separated with dedupe helper. |
| Node toolchain drift | Dependabot bumped Vitest 5/jsdom 31 requiring Node 22; local Node 20 failed to run tests, while CI used Node 22. | Added `engines.node >=22.22.2`, `.nvmrc` `22`, documented Node 22.22.2+; validated all frontend tests/build with portable Node 22.24.0; package-lock synced. |
| Legacy migration script | New profiles/reading tables need a default profile and entries when importing old DBs. | Updated `scripts/migrate_legacy_db.py` to create default profile and reading entries for imported books (migration tests still pass). |
| CI/permissions | New upload endpoint needs multipart support and security limits. | Added `python-multipart` runtime dependency; body cap + file-size cap; fixed URL endpoints only; no execution of CSV content; tests for 413/422. |

## Verification evidence

- Backend: `ruff check .` clean; `ruff format --check .` 60 files; `pytest`
  **63 passed** (1 harmless Starlette httpx deprecation warning); `pip-audit -r
  requirements.txt` clean.
- Alembic: `alembic check` clean; copy of live 0003 test DB (7 books) upgraded
  to `0004_reading_tracker` with profiles `[(1,'Owner')]`, 7 reading entries,
  7 books preserved.
- Frontend (Node 22.24.0): `npm run lint` clean; `npm run typecheck` clean;
  `npm run test` **5 files, 36 tests passed**; `npm run build` →
  `index-D1NC9lpU.js` 258.48 kB (77.98 kB gzip), `index-CaRZzQKi.css`
  10.93 kB (2.98 kB gzip), HTML 0.62 kB (0.38 kB gzip); `npm audit --omit=dev`
  clean.

## Not verified / remaining limits

- Single default profile only (M4 adds account UI/auth and active profile).
- No Goodreads CSV export yet; Additional Authors/binding/spoiler columns and
  cover images are not imported; year-only dates become Jan 1; import commits
  per row (partial import possible on unexpected DB errors).
- No shelf filter endpoint/UI (shelves displayed/edited on reading page/detail).
- No browser/axe E2E pass yet (M5).
- Feature branch PR pending push/CI; strict ruleset requires all three checks.
