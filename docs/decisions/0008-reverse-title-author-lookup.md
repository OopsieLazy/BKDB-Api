# ADR 0008 — Reverse title/author lookup for ISBN and cover prefill

- **Status:** Accepted
- **Date:** 2026-12-23
- **Deciders:** Owner, Agent
- **Related:** ADR 0003 ISBN lookup and covers, M3.6 owner direction

## Context

Owner question after M3.5: "is a reverse isbn possible? was name and author,
get isbn for cover?" An ISBN lookup only works once the owner already has an
ISBN. Many home-library books have their title and author on hand while the
ISBN is missing or on a barcode that is hard to type. Metadata providers expose
search by title/author, so the app can return matching editions with ISBNs and
covers for the owner to pick.

Constraints from the existing rules: external calls stay server-side, use fixed
provider URLs and shared timeout/User-Agent/redirect protections, never execute
or trust provider text, and nothing is saved until the owner explicitly
submits the book form. A search result is a suggestion, not a new book record.

## Decision

Add a server-side reverse lookup plus a form helper:

- **Endpoint:** `GET /api/lookup?title=...&author=...`. `title` is required
  (1–300 characters after schema validation; whitespace-only becomes 422),
  `author` is optional (max 200). Returns `list[BookLookupCandidate]` with
  `title`, `author_name`, optional `synopsis`, `date_published`, `publisher`,
  `page_count`, `isbn_10`, `isbn_13`, `cover_url`, and `source`
  (`open_library` or `google_books`).
- **Providers (`app/title_lookup.py`):**
  1. Open Library search (`https://openlibrary.org/search.json?title=...&author=...&limit=5&fields=...`).
  2. Google Books volumes search fallback
     (`https://www.googleapis.com/books/v1/volumes?q=intitle:"..." inauthor:"..."&maxResults=5`).
  Both use the shared `isbn_lookup.get_json` client: fixed provider hosts,
  8 s timeout, descriptive User-Agent, one-hop same-provider HTTPS redirect
  allowlist. Queries are built with `urlencode`; user input is never used as a
  URL. The first provider with results wins; Google Books is tried when Open
  Library fails or returns no usable matches.
- **Parsing:** normalize candidate identifiers with strict ISBN checksums,
  prefer ISBN-13 when present, keep only `https` covers (upgrade provider
  `http` to `https`), cap text lengths, accept pages 1–20000, accept years
  1000–2100 and fall back to Jan 1 for partial/impossible dates, keep at most
  five deduplicated candidates. Return `[]` when neither provider has a match;
  return 502 only when every provider call failed.
- **Frontend:** `BookForm` gains **Find editions for cover & ISBN**, using the
  title/author fields. It renders a flat candidate list (cover thumbnail with
  fallback, title, author, year, publisher, ISBN, provider) with a **Use this
  edition** button whose accessible name includes edition details. Choosing a
  candidate fills title/author/synopsis/date/publisher/pages/ISBN/cover into
  the existing Add/Edit form; the owner still reviews and saves explicitly.
  Empty results and provider failures show inline status/error messages.
- **No persistence or schema change:** no new table, migration, cache, or
  dependency. Every search is a live provider call with fixed timeout bounds.

## Options considered

| Option | Pros | Cons | Why not chosen |
| --- | --- | --- | --- |
| Server-side Open Library search + Google Books fallback (chosen) | Reuses existing provider safety, no API key, candidate editions with covers, testable service layer | Live provider availability/rate limits; up to two calls when first fails/empty | Chosen |
| Call Open Library/Google directly from the browser | Fewer server lines | Leaks provider choices/CORS issues, bypasses redirect allowlist and User-Agent, harder to test | Violates external-call rule |
| Manual title/author/ISBN entry only | No provider risk | Leaves the owner's original problem unsolved | Does not answer request |
| Scrape bookstore/Goodreads pages | Rich edition data | Breaks terms/robots, brittle HTML, security risk | Refused; Goodreads CSV only |

## Consequences

- **Positive:** quick cover + ISBN prefill when only title/author are known;
  works in both Add and Edit forms; no new runtime dependency or schema change;
  existing ISBN lookup remains unchanged; provider attribution shown.
- **Negative / trade-offs:** results depend on provider data quality (Open
  Library search by title can include related titles such as sequels; edition
  completeness varies); cover URLs are remote, so offline images still depend
  on provider availability; no local cache yet, so repeated searches hit the
  providers; Google Books quota can temporarily reduce results.
- **Follow-ups:** optional short-lived lookup cache, edition ranking/filtering
  (e.g. exact title match first), binding/publisher/extra authors from search
  results, browser/axe playtest in M5.
- **Revisit when:** rate limits or latency become annoying enough to justify a
  local cache or a keyed provider, or when accounts need per-user history.

## Verification (2026-12-23)

- Backend tests: `tests/test_title_lookup.py` covers Open Library parse/dedupe,
  Google Books fallback, unknown title (`[]`), all-provider failure (502),
  partial-date sanitization, API success/422 validation/502 mapping.
- Live smoke: `lookup_books_by_title_author("Dune", "Frank Herbert")` returned
  5 Open Library candidates; first had ISBN-13 `9780575018648` plus cover URL.
- Gates: `ruff check .`, `ruff format --check .`, `pytest` (68 tests), Alembic
  upgrade + `alembic check` on a temp DB, `pip_audit`; frontend (Node 22.24.0)
  lint/typecheck/45 tests/build/audit clean.
