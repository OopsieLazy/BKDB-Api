# ADR 0003 — ISBN metadata lookup, cache, and cover storage

- **Status:** Accepted
- **Date:** 2026-12-22
- **Deciders:** Owner, Agent
- **Related:** M2.5 roadmap, ADR 0001 (architecture), ADR 0002 (frontend)

## Context

M2.5 adds ISBN lookup so the Add/Edit form can prefill title, author, synopsis,
publication date, publisher, page count, and cover image. Research (2026-12)
confirmed: Open Library provides edition JSON (`/isbn/{isbn}.json`), author
records, and covers by cover ID; its API asks for an identifying User-Agent and
limits ISBN-keyed cover requests to roughly 100 per IP per 5 minutes. Google
Books provides `volumes?q=isbn:...` without a key initially (with quotas).
The backend already has a `book_images` table for future uploaded gallery
images and a books table with no ISBN fields. Alembic had not yet been
introduced, but the roadmap requires it before the first schema change.

## Decision

- **ISBN validation/normalization** lives in `app/isbn.py`: strip spaces,
  hyphens, and spreadsheet quotes (`="..."`), validate ISBN-10/13 checksums,
  store both `isbn_10` and `isbn_13`, and set `isbn_10` to NULL for 979-prefixed
  ISBN-13s.
- **Providers:** `app/isbn_lookup.py` calls Open Library first, fetching edition
  JSON and then the first author record when present; falls back to Google
  Books when Open Library has no match or errors. Both providers are parsed
  into one `IsbnLookup` schema with a `source` field (`open_library` or
  `google_books`) for attribution. Only fixed provider URLs are constructed; no
  URL comes from the client. Requests use an 8-second timeout, a descriptive
  User-Agent, at most one redirect only when it stays on an allowlisted
  provider HTTPS host (Open Library redirects `/isbn/{isbn}.json` to
  `/books/OL…M.json`), and `https` cover URLs only.
- **Caching:** results are stored in an `isbn_lookup_cache` SQLite table keyed
  by ISBN-13 with a 30-day freshness window. Repeat lookups (including ISBN-10
  vs ISBN-13 forms) do not hit the network. Corrupt cache payloads are ignored
  and refetched.
- **Endpoint:** `GET /api/isbn/{isbn}` returns 200 metadata, 422 for an invalid
  ISBN, 404 when neither provider knows it, and 502 when all providers fail.
  The React form prefills fields for user review; saving is still an explicit
  POST/PATCH.
- **Cover storage:** the primary cover URL is stored in `books.cover_url`
  (validated http/https URL, max 500 chars) because there is one primary cover
  and no need for a join on every list query; `book_images` stays available for
  uploaded gallery scans later. Image bytes are never stored in SQLite.
- **Migrations:** Alembic introduced with `0001_baseline` (M1 schema) and
  `0002_isbn_covers` (new book columns, indexes, cache table). Startup calls
  `app.migrations.run_migrations()`, which stamps pre-Alembic M1 databases at
  `0001_baseline` before upgrading so existing books are preserved.
- **UI direction (owner feedback 2026-12-22):** flatter list view with cover
  thumbnails, no per-book bubbles; single CSS radius token (`--radius`) for all
  rounded surfaces; routed separate book pages follow as M2.6.

## Options considered

| Option | Pros | Cons | Why not chosen |
| --- | --- | --- | --- |
| Store cover URL on `books.cover_url` (chosen) | Simple, no join for list thumbnails, one primary cover | Multiple gallery images need `book_images` later | Chosen; gallery table remains for uploads |
| Put primary cover in `book_images` with join | Normalized gallery model | Extra join/ordering ambiguity for one cover | More complexity than M2.5 needs |
| Cache responses in files/memory | No schema change | Lost on restart; no DB backup coupling | SQLite cache matches local-first model |
| Provider only Open Library | Simpler | Missing editions/covers; downtime blocks lookup | Google Books fallback improves coverage |
| Scrape Goodreads/big retailers | Wider metadata | Terms-of-service risk, brittle, not needed | Rejected; use documented open APIs |

## Consequences

- **Positive:** quick ISBN prefill with cover art, normalized identifiers,
  searchable ISBN fields, cached lookups respect provider rate limits, existing
  libraries upgrade in place, provider attribution available in the form message.
- **Negative / trade-offs:** provider data can be incomplete or have only a
  year for publication date (stored as Jan 1); covers are hotlinked from
  provider URLs; no offline cover cache yet; cache TTL means provider data can
  be stale up to 30 days; Open Library author lookup adds a second request per
  uncached ISBN; Google Books quota/key may matter under heavy use.
- **Follow-ups / owners:** M2.6 routed book pages/Indigo-inspired refinements;
  M3 reading tracker + Goodreads CSV; M5 local cover cache/upload, audits.
- **Revisit when:** provider limits become a problem, we need multiple covers/
  uploads, or we want to cache images locally.

## Verification

- Backend: 39 pytest tests pass (including ISBN checksum/conversion, Open
  Library parsing, redirect allowlist/refusal, Google Books fallback/failure,
  API cache behavior, invalid ISBN/cover/page validation, and Alembic
  fresh-database startup).
- Manual upgrade smoke: a copy of the pre-Alembic 4-book M1 `test-library.db`
  upgraded to `0002_isbn_covers`, preserving all 4 books and adding nullable
  ISBN/cover columns.
- Frontend: strict typecheck, oxlint, 20 Vitest tests including ISBN prefill and
  cover display, production build passing.
