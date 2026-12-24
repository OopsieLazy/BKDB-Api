# ADR 0006 — Reading entries, shelves, and Goodreads CSV import

- **Status:** Accepted
- **Date:** 2026-12-23
- **Deciders:** Owner, Agent
- **Related:** M3 roadmap, ADR 0001 architecture, ADR 0003 ISBN/covers, M4 accounts

## Context

M3 turns Bookshelf into a personal Goodreads replacement: read/not-read status,
ratings, reviews/private notes, dates, progress, owned copies, custom shelves,
and porting a Goodreads library. Goodreads' public API is retired, so the only
supported port is its Export Library CSV. Accounts are M4; until then the app
has one local owner. Architecture requires a canonical book row with
per-profile reading state so M4 can add accounts without duplicating books.

## Decision

- **Profiles/reading entries/shelves:** migration `0004_reading_tracker` adds
  `profiles` (default id 1 `Owner`), `shelves` (`profile_id`, `name`, unique),
  `reading_entries` (`profile_id`, `book_id`, unique per pair; status
  `want_to_read|reading|read`, rating 1–5, review/private notes up to 50k,
  `date_added/date_started/date_read`, `current_page`, `owned_copies`,
  `read_count`, timestamps; DB checks mirror validation), and
  `reading_entry_shelves` join table. Existing books are backfilled with a
  default `want_to_read` entry; new books get one in `crud.create_book`.
- **API modelling:** `Book.readings` holds all profile entries; `Book.reading`
  property exposes the default profile's entry for `BookRead.reading` (M4 will
  switch this to the active profile). `PATCH /api/books/{id}/reading` accepts
  partial `ReadingUpdate`, reuses shelves case-insensitively, replaces shelves
  when supplied (`[]` clears), rejects explicit null for non-null fields,
  returns updated `BookRead` so frontend caches stay coherent. `GET /api/books`
  supports `reading_status=` filter; invalid values return 422.
- **Goodreads CSV (`POST /api/import/goodreads`):** multipart upload (5 MB cap)
  using `python-multipart`, default `dry_run=true` (preview only), explicit
  `dry_run=false` to write, optional default `division_id` (default 000) and
  `collection` for new books. Robust UTF-8/header checks; required Title/
  Author; optional ISBN/ISBN13 normalized with warnings for invalid values;
  status mapped from `Exclusive Shelf` (`to-read`→want_to_read,
  `currently-reading`→reading, `read`→read); rating 0→null; dates parsed from
  `YYYY/MM/DD`, `YYYY-MM-DD`, `MM/DD/YYYY`; custom `Bookshelves` de-duplicated
  and exclusive shelf names excluded; owned copies/read count defaulted.
- **Idempotent matching:** existing books matched by Goodreads Book Id →
  ISBN-13 → ISBN-10 → case-insensitive title+author. Re-import updates reading
  entry/shelves and fills missing metadata only (never overwrites user edits),
  so repeated imports do not duplicate books. Each row commits separately;
  failures roll back that row only and are reported.
- **Frontend:** `/books/:id/reading` ReadingPage edits status/rating/dates/
  progress/copies/read count/shelves/review/private notes; `/import` ImportPage
  uploads CSV, previews counts/errors/warnings, then confirms import;
  BookDetail shows reading summary/shelves/review + Update reading link;
  Library rows show `Want to read / Reading / Read · rating` and a Reading
  status filter; header Import link. Node engine is now **>=22.22.2** (Vitest 5
  / jsdom 31 after Dependabot) with `.nvmrc` `22` and docs/CI guidance.
- **M4 handoff:** profiles table exists but UI/API still use default profile 1;
  M4 ADR will add account/auth UI and select the active profile.

## Options considered

| Option | Pros | Cons | Why not chosen |
| --- | --- | --- | --- |
| Reading fields directly on books | Fewer joins | Breaks per-profile model; M4 rewrite | Rejected; entries now avoid future migration |
| JSON shelves on reading entry | Simple | Harder filter/reuse/consistency | Relational shelves + join used |
| Accept CSV via raw body/text endpoint | No new dependency | No standard file upload UI/Tests | Multipart UploadFile chosen |
| Import by title only | Simple | Duplicates and wrong matches | Multi-key matching chosen |

## Consequences

- **Positive:** full reading state + Goodreads port with preview/idempotence;
  books remain canonical; shelves reusable; existing libraries upgrade in place
  and keep all books; backend validation and DB checks align.
- **Negative / trade-offs:** single default profile until M4; Goodreads
  Additional Authors, binding, spoiler flag, and "Bookshelves with positions"
  are not imported; year-only publication dates become Jan 1; no CSV export yet;
  no shelf-specific API filter; import does per-row commits (partial import on
  unexpected errors, reported per row); covers not imported by CSV.
- **Follow-ups / owners:** M4 accounts select profile; M3.5 optional Goodreads
  export/compatible CSV; shelf filter/listing; progress pages vs page_count UI;
  browser/axe pass (M5).
- **Revisit when:** multi-user accounts arrive (profile-scoped reading queries),
  or Goodreads export format changes.

## Verification

- Backend **63 tests** (14 new reading/import tests): defaults, partial
  reading patch, explicit clear, shelf case-insensitive reuse, status filter
  validation, 404s, cascade delete, CSV preview default, import books/reading/
  shelves, idempotent re-import updates, ISBN match without duplicate, bad CSV/
  bad division/oversize 413/warnings/skipped required fields.
- Alembic `alembic check` clean; temp copy of 0003 test DB (7 books) upgraded
  to `0004_reading_tracker` with 7 reading entries and default profile.
- Frontend **36 tests** (reading helpers, router/API updates, ReadingPage,
  ImportPage preview/confirm flow, status filter); build 77.98 KB gzip JS /
  2.98 KB gzip CSS; `npm audit --omit=dev` clean.
