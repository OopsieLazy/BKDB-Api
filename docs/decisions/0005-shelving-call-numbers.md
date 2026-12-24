# ADR 0005 — Strict DDC number + local shelving collection and call number

- **Status:** Accepted
- **Date:** 2026-12-23
- **Deciders:** Owner, Agent
- **Related:** M2.7 roadmap, M5 Dewey/location notes, ADR 0001/0003

## Context

The owner example: *Scythe* by Neal Shusterman is strict DDC **813.6**
(American fiction, 21st century). Most public and school libraries do not
shelve it by Dewey; they place it in a separate **YA Fiction** section under a
local label such as **YA SHU** (collection prefix + author cutter), or **FIC
SHU** in adult Fiction. M2.5 only stored a three-digit Dewey division and
local call numbers were absent, so the app could not record both the strict
classification and the shelf location people actually use.

## Decision

Store both schemes on `books` (nullable additive columns, migration
`0003_shelving`):

- **`dewey_number`** (`String(32)`): strict DDC notation, 3 digits + optional
  decimal (`813.6`, `005.133`). The API validates format and that the number
  belongs to the selected division: `floor(first_three_digits / 10) * 10` must
  equal `division_id` (e.g. 813.6 → division 810). PATCH validates the
  effective division/number pair and rejects moves that strand a mismatched
  number unless both are supplied/cleared.
- **`collection`** (`String(80)`, indexed): local shelving section label
  (`Fiction`, `YA Fiction`, `Non-Fiction`, `Reference`, plus future custom
  labels accepted by the API). Whitespace is collapsed/trimmed; case is kept
  for display, matching/filtering is case-insensitive.
- **`call_number`** (`String(40)`): local shelf label (`FIC SHU`, `YA SHU`).
  Normalized uppercase/collapsed spaces; allowed letters, digits, spaces,
  periods, hyphens, apostrophes; blank becomes NULL.
- **Filter/search:** `list_books` accepts `collection` (case-insensitive exact
  match) and search also matches `dewey_number`, `collection`, `call_number`.
- **Frontend:** BookForm adds Dewey number, Collection select, and Shelf call
  number with a **Suggest call code** helper (`Fiction`→`FIC`, `YA Fiction`→
  `YA`, `Reference`→`REF`, plus first three letters of author's surname; e.g.
  `YA Fiction` + `Neal Shusterman` → `YA SHU`). It is an editable starting
  label, not a formal Cutter-Sanborn table. Library filter adds Collection;
  list meta shows `YA Fiction · YA SHU · DDC 813.6`; detail shows all fields.
- **Robustness:** backend and frontend validations mirror each other, explicit
  PATCH nulls clear fields, Alembic 0003 upgrades existing DBs without altering
  rows, and tests cover format/mismatch/filter/search/normalization.
- **M5 adjustment:** full DDC number and local call number/collection moved
  earlier into M2.7; M5 still covers DDC section seed/curation, home
  location/shelf/box, cover uploads, stats, backup/restore.

## Options considered

| Option | Pros | Cons | Why not chosen |
| --- | --- | --- | --- |
| Replace Dewey division with free-text call number | Simple | Loses DDC hierarchy/filtering, no consistency | Rejected; both schemes matter |
| Separate `call_numbers` table | Could hold multiple labels | Overkill for one shelf label per copy; joins/UI complexity | Columns suffice now; revisit for multiple copies |
| One combined free-text "location" | Fewest fields | Can't filter/display strict DDC vs local shelving separately | Chosen split fields are explicit |
| Fixed enum for collection | Typo-proof | Custom school/library sections | API flexible; frontend offers common options + existing custom |

## Consequences

- **Positive:** owner can catalogue *Scythe* as 813.6 under YA Fiction / YA SHU
  (or FIC SHU), search/filter by collection or shelf code, and still use DDC
  divisions/filters; existing rows unchanged (new fields NULL).
- **Negative / trade-offs:** two classification concepts can confuse new
  users; suggestion is heuristic (not true Cutter table); collection filter in
  UI offers standard options only (API allows custom strings); no multiple
  copies/shelf locations yet.
- **Follow-ups / owners:** M5 location/shelf/box + section seed; M3 reading
  tracker; improve filter option discovery if custom collections are used.
- **Revisit when:** multiple copies per title or full Cutter/Sanborn
  integration is needed.

## Verification

- Backend **49 tests** (10 new shelving tests): normalization, Scythe example,
  search/collection filter, PATCH update/clear/move rules, format and
  division-mismatch 422s, invalid call-number characters, blank-to-null.
- Alembic `alembic check` clean; `/tmp`-style copy upgrade from `0002_isbn_covers`
  to `0003_shelving` preserved 6 books and added the columns.
- Frontend **30 tests**: `shelving.ts` helper tests (YA SHU/FIC SHU suggestion,
  division mapping, shelf summary), API collection query, App Scythe flow
  (mismatch error → 810 → YA Fiction → Suggest → save → detail shows 813.6/YA
  Fiction/YA SHU), collection filter. Build 76.04 KB gzip JS / 2.75 KB gzip CSS.
