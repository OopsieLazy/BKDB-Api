# ADR 0015 — Shared library tags

- **Status:** Accepted
- **Date:** 2026-12-24
- **Deciders:** Owner, Agent
- **Related:** M5 library organization/data completeness, ADR 0006 reading
  shelves, ADR 0014 home location

## Context

M5.1 added shared home location. M5 also calls for **tags**, distinct from the
per-profile reading shelves/tags created in M3 (which are scoped to a reading
entry/profile). Library tags describe the shared catalogue itself (e.g.
`signed`, `favorites`, `reference`) and should be searchable/filterable across
profiles.

## Decision

Add shared library tags as a normalized many-to-many relationship:

- **Schema (migration `0007_tags`):** `tags(id, name unique, created_at)` and
  `book_tags(book_id FK cascade, tag_id FK cascade, composite PK)`, index on
  `tag_id` and unique index on `tags.name`. Downgrade drops `book_tags`, then
  `tags`.
- **Model:** `Tag` with `books`; `Book.tag_rows` relationship (eager-loaded via
  `selectinload`), `Book.tags` property returns tag names sorted
  case-insensitively. Association rows cascade-delete with book/tag.
- **API:**
  - `BookCreate`/`BookUpdate` accept optional `tags: list[str]`; validator
    trims/collapses whitespace, dedupes case-insensitively, max 40 chars per
    tag, max 30 tags (422 on violation); blank entries ignored; null/[] clears
    on PATCH; create/update reuse existing tag spelling case-insensitively via
    `crud.resolve_tags`.
  - `BookRead` includes `tags: list[str]`; list/detail/create/update return it.
  - `GET /api/books?tag=` filters by a tag case-insensitively; `search=` also
    matches tag names.
  - `GET /api/tags` returns tags attached to at least one book, alphabetical
    case-insensitive (`TagRead`), for filter choices.
- **Frontend:** `Tag` type + `listTags` API; App loads tags with metadata and
  passes to `LibraryPage`; library toolbar adds a **Tag** filter select;
  Add/Edit `BookForm` adds **Tags (optional)** comma input parsed by
  `parseTagsInput`; `BookDetail` shows a **Tags** grid entry (`None` if empty).
  Tags remain shared catalogue metadata (not profile-scoped).
- No new dependencies.

## Options considered

| Option | Pros | Cons | Why not chosen |
| --- | --- | --- | --- |
| Normalized `tags` + `book_tags` (chosen) | Reuse, searchable/filterable, clean joins, case-insensitive reuse | Migration + join eager load | Chosen |
| Comma string column on books | Trivial | Hard to filter/reuse/dedupe; messy queries | Rejected |
| Reuse per-profile reading shelves as tags | Already exists | Per-profile; owner library organization wants shared catalogue tags | Rejected |

## Consequences

- **Positive:** shared tags across profiles; filterable/selectable from library
  toolbar and searchable; clean reuse with existing spelling; book detail/form
  show tags; no dependency; existing shelves remain per-profile and separate.
- **Negative / trade-offs:** orphan tag rows remain in `tags` table after last
  book unlinks them (not listed by `/api/tags`; harmless, can prune later);
  tag management is via books (no rename/delete-tag endpoint yet); free-text
  synonyms not merged automatically.
- **Follow-ups:** tag rename/delete/cleanup, tag chips in true list/wheel,
  multi-tag filter or counts, cover upload/cache + backup/restore remaining M5.

## Verification

- Backend: **80 tests passed** (tag normalize/reuse/search/filter/profile-shared
  /delete-cleanup, validation, 0006→0007 migration test); ruff check/format
  clean; Alembic temp `upgrade head` + `check` clean at `0007_tags`;
  `pip_audit` clean.
- Frontend: **8 files, 61 tests passed** (parseTagsInput helper, add/detail
  tags assertions, tag filter App test); lint/typecheck clean; build
  `index-Bs2dN1co.js` 278.55 kB (83.15 kB gzip),
  `index-CSLgt8Cn.css` 29.21 kB (6.71 kB gzip), HTML 0.38 kB gzip; `npm audit`
  clean.
