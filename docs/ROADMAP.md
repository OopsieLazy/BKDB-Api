# Roadmap

> **Owner-approved direction (2026-12-21 prompt):** build the Bookshelf
> database/API/React frontend as a Dewey Decimal home library tracker and a
> personal Goodreads replacement (read/not-read checklist, reading status,
> ratings/reviews, shelves, accounts, Goodreads library port). AI-assisted code
> only, industry-standard git/PR workflow, tracked CI/docs, local-only AI rules.
>
> Only the owner can approve, reorder, remove, or add milestones; agents may
> propose changes. Status values: `Done`, `In progress`, `Approved`, `Blocked`.

## Summary

| # | Milestone | Outcome | Status |
| --- | --- | --- | --- |
| M0 | Foundation | Worktree-safe repo hygiene, contributor/style/architecture docs, roadmap, ADR, local AI rules/skills, PR template, CI | **Done** (2026-12-21) |
| M1 | Backend industry refactor | FastAPI `app/` package (SQLAlchemy models, Pydantic schemas, crud, routers, corrected Dewey seed), FK enforcement, pytest suite, legacy DB migration script | **Done** (2026-12-21) |
| M2 | React frontend foundation | Strict TypeScript Vite app: API module, library list/search/filter by Dewey, load-more pagination, add book form, book detail/edit/delete, empty/error states, tests | **Done** (2026-12-22) |
| M2.5 | ISBN lookup & covers | ISBN-10/13 validation/normalization; Open Library primary + Google Books fallback; server-side caching; cover display/prefill; tests | **Done** (2026-12-22) |
| M2.6 | UI refinement & routed book pages | Indigo-inspired simple browse; separate book pages with URLs; local cover handling and further visual polish as owner guides; continues single-radius system | **Done** (2026-12-23) |
| M2.7 | Shelving collections & call numbers | Strict DDC number (e.g. 813.6) + local collection (YA Fiction) + shelf code (FIC/YA SHU), suggestions, collection filter/search, migration | **Done** (2026-12-23) |
| M3 | Reading tracker + Goodreads port | Read/not-read status, ratings, reviews, shelves/tags, dates, progress, Goodreads CSV preview/idempotent import | **Done** (2026-12-23) |
| M3.5 | Kiosk wheel selector (owner-directed) | Library List \| Wheel toggle; wrap-around 3D cover ring, drag/inertia/snap, keyboard/buttons, center-select/open, all filtered books up to 200 | **Done** (2026-12-23) |
| M3.6 | Reverse title/author lookup + visual polish (owner-directed) | `GET /api/lookup` returns matching editions/ISBNs/covers (Open Library search → Google Books fallback) for Add/Edit prefill; 4px sharp radius, flatter UI, wider poster wheel covers | **Done** (2026-12-23) |
| M4 | Accounts & profiles | Local profiles (no passwords, loopback-safe), profile CRUD, per-profile reading/shelves scope, shared catalogue, profile switcher + `/profiles` | **Done** (2026-12-23) |
| M4.5 | UI overhaul (owner-directed, post-skeleton) | Editorial reading-room visual system across header/list/toolbar/wheel/detail/forms/import/profiles, square edges everywhere, dark kiosk stage with large poster covers, cover URL sharpener, responsive/a11y polish (ADR 0010/0011) | **Done** (2026-12-24) |
| M4.6 | MAL-style reading lists (owner-directed) | Five statuses (Want to read, Currently reading, Completed, On hold, Dropped), compact dashboard List dropdown, per-row quick status select, per-profile persistence, migration 0005 (ADR 0012) | **Done** (2026-12-24) |
| M4.7 | True list view (owner-directed) | Third library view: text-only slim boxes (title, author, status select), no covers; alongside List and Wheel (ADR 0013) | **Done** (2026-12-24) |
| M5 | Library organization & data completeness (In progress) | Home location/shelf/box tracking; tags; cover upload/local cache; backup/restore/export; optional Dewey section seed/multiple copies; data model finalized before UI rebuild | **In progress** |
| M6 | UI rebuild & UX polish (owner-directed, expected longest phase) | Full frontend rebuild after skeleton/data complete: design system & componentization, every screen/flow, responsive/accessibility, motion, browser E2E/visual/axe checks, UX refinement | Approved |
| M7 | Release hardening, hosting & ops | Performance/a11y audit, dependency audit, backup/restore ops docs, auth ADR if LAN/hosting, release checklist/tag, finalized CHANGELOG/docs | Approved |

## M0 — Foundation (Done 2026-12-21)

**Goal:** a clean, documented, verify-first starting point in a separate
working copy so AI-assisted work can proceed without risking the original folder.

- [x] Separate git worktree `../BKDB-Api-ai` on short-lived branch; untracked
  frontend scaffold and HTML reference copied in; original folder untouched.
- [x] Tracked repo hygiene: `.gitignore`, `.gitattributes`, `.editorconfig`,
  untrack `.idea/`, `__pycache__/`, `bookshelf.db`, unrelated `Research Papers/`
  (kept on disk, ignored).
- [x] Tracked project docs: `README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`,
  `LICENSE` (MIT), `docs/STYLE.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`,
  `docs/DEVELOPMENT.md`, `docs/decisions/0000-template.md`,
  `docs/decisions/0001-architecture.md`.
- [x] Tracked CI workflow (backend + conditional frontend job) and PR template.
- [x] Local-only (git-ignored) `deepseek.md`, `AGENTS.md`, `opencode.jsonc`,
  `docs/skills.md`, `docs/HANDOFF.md`, and repo-scoped skills
  (`verify-bookshelf`, `add-api-feature`, `prepare-pr`).
- [x] Senior review note for M0.

**Exit criteria:** clean `git status` except ignored local files; docs/roadmap
present; local OpenCode instructions load `deepseek.md`; M0 committed and
verified.

## M1 — Backend industry refactor (Done 2026-12-21)

**Goal:** replace the single-file `main.py` with the industry-standard layout
from the explained review while keeping the owner's plain voice and fixing all
confirmed API/database bugs.

- [x] `app/` package: `config.py`, `database.py` (SQLite FK hook + `get_db`
  yield), `models.py` (Dewey class/division/section, authors, books, images),
  `schemas.py` (BookCreate/BookUpdate/BookRead, AuthorRead, Dewey read schemas),
  `crud.py` (no HTTP; case-insensitive author find/create; joined queries;
  search/filter/pagination; cascade image delete), `seed.py` (DDC 23 labels with
  corrected 200s), `routers/` (`books`, `authors`, `dewey`), `main.py`
  (lifespan create+seed, CORS, `/health`).
- [x] REST semantics: POST create (201), GET read/list (200/404), PATCH partial
  update (200/422), DELETE by id (204/404), DELETE only one row with duplicate
  titles, missing books 404 not empty list, clear validation errors.
- [x] One-time `scripts/migrate_legacy_db.py`: read old `bookshelf.db` schema
  unchanged, write new schema (authors, books, images, corrected seed); never
  modify original.
- [x] Tooling: `requirements.txt`, `requirements-dev.txt`, `pyproject.toml`
  (ruff + pytest), `.env.example`; fix README quick start.
- [x] Tests: health, create/read/list/search/patch/delete, 404/422, author
  reuse case-insensitive, same-title books separate, FK enforcement, Dewey
  seed/200s labels/seed-once, CORS, legacy migration (21 tests passing).
- [x] Verification: `ruff check .`, `ruff format --check .`, `pytest` all pass;
  senior review note `docs/reviews/2026-12-21-m1-backend-refactor-review.md`;
  live uvicorn + migration smokes passed; docs updated.
- [x] Remove the obsolete single-file `main.py` from the branch (history keeps
  it; migration script documents legacy schema).

**Exit criteria:** fresh server starts with corrected seed; full pytest suite
green; legacy migration preserves data on a copy; docs/commands accurate.

## M2 — React frontend foundation (Done 2026-12-22)

**Goal:** replace the Vite starter with the real library interface in strict
TypeScript.

- [x] Migrate `frontend/` to React 19 + Vite + strict TypeScript; plain CSS
  design tokens, oxlint, Vitest + Testing Library.
- [x] API module (`src/api.ts`) with shared FastAPI error parsing; Vite `/api`
  proxy to `http://127.0.0.1:8000` (verified live; stale `vite.config.js`
  removed).
- [x] Library view: searchable list, author and Dewey division filters with
  clear, load-more pagination via `skip`/`limit` (12 per page), empty/loading/
  error/retry states (read-status filters arrive with M3).
- [x] Add Book form: title, author, synopsis, publication date, Dewey division
  select (nested classes → divisions); ISBN input arrives in M2.5.
- [x] Book detail/edit/delete with accessible confirmation; responsive,
  keyboard-friendly, AA-token contrast, reduced-motion support.
- [x] Tests + build + lint/typecheck green: `tsc --noEmit` clean, oxlint clean
  (no warnings), **18 tests** in 2 files, production build 73.45 KB gzip JS /
  2.63 KB gzip CSS / 0.38 KB HTML; review note
  `docs/reviews/2026-12-22-m2-frontend-foundation-review.md`; ADR 0002.
- [x] Live dev proxy smoke with throwaway backend DB (dewey, create 201, search
  200); temp processes/DB cleaned up.

**Exit criteria:** real library UI works against `/api` through Vite dev proxy,
gates pass, docs/ADRs updated. Browser visual/axe pass remains recommended for
M5 hardening; production same-origin serving remains with hosting work.

## M2.5 — ISBN lookup and covers (Done 2026-12-22)

- [x] Validate/normalize ISBN-10/13 (checksum, strip hyphens/spaces/CSV-Excel
  artifacts) and store both normalized forms (979 ISBN-13 has no ISBN-10);
  ISBN searchable in the library.
- [x] Server-side `GET /api/isbn/{isbn}` with provider adapter: Open Library
  primary (edition JSON + author record + cover ID; descriptive User-Agent) →
  Google Books fallback; 8 s timeout, one-hop allowlisted redirect handling,
  30-day SQLite cache (`isbn_lookup_cache`), fixed provider URLs only;
  422/404/502 semantics.
- [x] Alembic introduced (`0001_baseline` + `0002_isbn_covers`); startup
  upgrades fresh and pre-Alembic M1 databases while preserving books. Cover URL
  stored on `books.cover_url` (validated http/https, max 500); `book_images`
  remains for future gallery uploads; ADR 0003.
- [x] UI: ISBN field + "Look up ISBN" button prefills title, author, date,
  synopsis, publisher, pages, normalized ISBN, and cover preview in the Add/Edit
  form; user reviews and saves explicitly; lookup loading/error/source status.
- [x] Owner UI feedback folded in: flat list rows with cover thumbnails (no
  per-book bubbles), cover in detail panel, single CSS radius token, fillet/
  concentric seating rule documented; separate routed book pages moved to M2.6.
- [x] Tests/docs: **39 backend tests** (ISBN normalization/providers/fallback/
  errors/redirect allowlist/API cache/validation/migrations), **20 frontend
  tests**, strict
  typecheck + oxlint clean, production build 74.32 KB gzip JS / 2.69 KB gzip
  CSS; ADR 0003; review `docs/reviews/2026-12-22-m2.5-isbn-covers-review.md`.

## M2.6 — UI refinement & routed book pages (Done 2026-12-23, owner-directed)

**Goal:** keep improving the UI as we go, toward an Indigo-inspired but simpler
library experience, without bloating the app.

- [x] Separate pages with real URLs: `/` library, `/books/new`,
  `/books/:id`, `/books/:id/edit`, unknown-route not-found; History API router
  with `popstate` back/forward support and semantic `AppLink` anchors (new-tab
  modifiers preserved); ADR 0004.
- [x] Deep-link details load via new `getBook(id, signal)` with cache-first
  `useBook` hook, abort/retry, create/update/delete cache coherence and list
  reload on return; right-hand panel removed.
- [x] Flat list/no-bubble home page stays; cover thumbnails fall back to code
  placeholders on load error (`onError`); detail cover fallback; search hint
  includes ISBN; responsive layout kept.
- [x] Single `--radius` token retained with fillet/concentric relation
  documented; no new runtime dependencies (ADR 0004); deeper Indigo-style
  browse/grid toggle remains available as future owner-directed polish.
- [x] Tests/docs: **26 frontend tests in 3 files** (router parsing, API
  `getBook`, App route/deep-link/back-forward/edit/delete/pagination/cover
  fallback), strict typecheck + oxlint clean; build 75.02 KB gzip JS / 2.74 KB
  gzip CSS; review `docs/reviews/2026-12-23-m2.6-routed-pages-review.md`.

## M2.7 — Shelving collections & call numbers (Done 2026-12-23, owner-directed)

**Goal:** record both strict DDC classification and the local shelving labels
people actually use (e.g. *Scythe*: DDC `813.6`, YA Fiction, `YA SHU`).

- [x] Migration `0003_shelving`: nullable `books.dewey_number` (32),
  `books.collection` (80, indexed), `books.call_number` (40); ADR 0005.
- [x] Validation/normalization: strict DDC `3 digits` + optional decimal,
  must belong to chosen division (`floor(first3/10)*10`); collection trimmed/
  collapsed ≤80; call number uppercase/spaces-collapsed ≤40 allowed chars;
  blanks → NULL; PATCH validates effective division/number pair and allows
  clearing; existing rows unchanged.
- [x] Search covers DDC number, collection, call code; `GET /api/books?collection=`
  case-insensitive filter.
- [x] Frontend: form fields for Dewey number, Collection select, Shelf call
  number + Suggest call code (YA Fiction + Shusterman → YA SHU); mirrored
  validation; Collection filter; row summary (`YA Fiction · YA SHU · DDC
  813.6`); detail metadata.
- [x] Tests/docs: **49 backend + 30 frontend tests**; Alembic check clean;
  0002→0003 upgrade on live test DB copy preserves 6 books; audits clean;
  M2.7 review; build 76.04 KB gzip JS / 2.75 KB gzip CSS.

## M3 — Reading tracker + Goodreads library port (Done 2026-12-23)

**Goal:** the app works as a personal Goodreads replacement and can import an
existing Goodreads library.

- [x] Schema/migration `0004_reading_tracker`: profiles (default id 1),
  shelves, reading entries (status want_to_read/reading/read, rating 1–5,
  review/private notes, date added/started/read, current page, owned copies,
  read count, timestamps, checks/uniques), reading-entry shelves join,
  `books.goodreads_book_id`; existing books backfilled with default entries.
- [x] ADR 0006 for reading model, shelves, and Goodreads CSV mapping.
- [x] Goodreads CSV import `POST /api/import/goodreads`: multipart upload
  (5 MB cap), preview default/dry-run, explicit confirm, ISBN/ISBN13 normalize
  + warnings, rating/date parsing, exclusive shelf → status, custom shelves
  de-duped, owned copies/read count defaults, multi-key matching (Goodreads ID
  → ISBN → title+author), fills missing metadata only, idempotent re-import,
  per-row error/warning report; no scraping.
- [x] Frontend: ReadingPage (`/books/:id/reading`) status/rating/dates/
  progress/copies/shelves/review/notes; ImportPage (`/import`) preview +
  confirm; detail reading summary; library list reading summary + Reading
  status filter; header Import link.
- [x] Tests/docs: **63 backend + 36 frontend tests**, Alembic check clean,
  0003→0004 live copy upgrade preserved 7 books + backfilled 7 entries;
  audits clean; build 77.98 KB gzip JS / 2.98 KB gzip CSS; Node 22.22.2+
  (`engines`, `.nvmrc`); M3 review; ADR 0006.
- [ ] Follow-ups (deferred): Goodreads-compatible CSV export, shelf filter,
  stats/dashboard, multiple authors import (Additional Authors), cover images
  on CSV import.

## M3.5 — Kiosk wheel selector (Done 2026-12-23, owner-directed)

**Goal:** Spotify-playlist/kiosk-style circular selector with covers visible
left/right, drag spinning the wheel horizontally with z-depth.

- [x] Owner decisions: Library List | Wheel toggle; circular wrap-around ring;
  center selects, side click spins, center/Enter/Open button opens book; wheel
  requests all filtered books up to 200, list keeps 12/page Load more.
- [x] `WheelSelector` + `wheel.ts`: CSS 3D perspective stage, signed circular
  offsets, max 9 nearby cards rendered, responsive depth vars; pointer
  drag/threshold/capture with velocity-inertial snap and reduced-motion jump;
  keyboard Arrow/Home/End/Enter; Previous/Next/Open + live selected panel;
  cover fallback; no new dependency; ADR 0007.
- [x] Functions: List/Wheel toggle in library header; wheel refetch on
  toggle/filters; center reset via filter key; list mode unchanged.
- [x] Tests/docs: **42 frontend tests / 7 files** (offsets/wrap/window, center
  open, side spin, keyboard/wrap/next, drag snap, App toggle + `limit=200` +
  navigation); build 79.79 KB gzip JS / 3.55 KB gzip CSS; audits clean;
  review `docs/reviews/2026-12-23-m3.5-wheel-selector-review.md`.
- [ ] Follow-ups: browser visual/touch playtest (M5), optional mouse-wheel
  mapping/status on covers/persisted view mode.

## M3.6 — Reverse title/author lookup + visual polish (Done 2026-12-23, owner-directed)

**Goal:** owner asked whether title + author can reverse-lookup an ISBN and
cover, plus less bubbly UI, consistent sharp 2–6px edges, and wider
poster-like wheel covers.

- [x] Backend `GET /api/lookup?title=&author=`: Open Library search primary,
  Google Books search fallback via shared fixed-provider/timed/User-Agent
  client; normalize/prefer ISBN-13, https cover upgrade, text/page/date caps,
  dedupe, max 5 candidates; 200/422/502 semantics; no schema/cache/dependency;
  ADR 0008.
- [x] Frontend Add/Edit `BookForm`: **Find editions for cover & ISBN** button
  uses title/author; flat candidate rows with cover fallback, year, publisher,
  ISBN, provider; **Use this edition** prefills fields/cover/ISBN without
  saving; empty/error states; `EditionOption` accessible names; tests.
- [x] Visual polish: single `--radius` token 12px → 4px, flatter shadow, flat
  wheel stage, wider poster-like wheel cards (4/5 covers) + responsive spacing;
  `BookDetail`/list/etc inherit sharper edges.
- [x] Fixed `WheelSelector.animateTo` clock bug found by flaky tests (mixed
  `performance.now()` start with rAF timestamps); repeats now stable.
- [x] Tests/docs: **68 backend tests** (+5; 4 title-lookup service/API + date
  sanitization) and **45 frontend tests / 7 files** (+3; API lookup + edition
  picker success/failure flows); live Open Library smoke returned 5 candidates
  for Dune/Frank Herbert; build 80.48 KB gzip JS / 3.72 KB gzip CSS; audits
  clean; Alembic upgrade+check clean on temp DB; review
  `docs/reviews/2026-12-23-m3.6-reverse-lookup-polish-review.md`.
- [ ] Follow-ups: optional lookup result cache, exact-title ranking/filtering,
  binding/multiple authors from search, browser visual/axe pass (M5).

## M4 — Accounts & profiles (Done 2026-12-23; local profiles chosen)

**Goal:** multiple local readers can track their own reading state against one
shared home-library catalogue, with explicit safety boundaries.

- [x] ADR 0009 comparing local profiles (no password, localhost) vs
  password/session auth for LAN exposure; chose local profiles for M4 and
  documented that real auth needs a new ADR before any remote/LAN exposure.
- [x] `profiles` CRUD (`GET/POST /api/profiles`, `PATCH/DELETE
  /api/profiles/{id}`): case-insensitive unique names, validation, default
  profile (id 1) renameable but not deletable; custom delete cascades only that
  profile's reading entries/shelves; no migration needed (M3 `0004` tables).
- [x] `profile_id` query parameter (default 1, 404 unknown/422 invalid) on
  books list/get/create/update, reading PATCH, Goodreads import; profile-aware
  `BookRead.from_book`; scoped `reading_status` filter; profile creation
  backfills default entries; new/imported books get entries for all profiles;
  Goodreads import targets selected profile only.
- [x] Frontend: header **Profile** selector persisted in `localStorage`
  (validated against server list), `/profiles` management page (create,
  switch, rename, two-step delete; default protected), API profile_id
  threading, cache clear + remount on switch, responsive CSS, ADR/review.
- [x] Tests/docs: **72 backend tests** (+4 profiles file) and **49 frontend
  tests / 7 files** (+4: profile API CRUD, profile-id URL scoping, header
  switcher, `/profiles` flow); build 273.21 KB JS (81.91 KB gzip) / 16.80 KB
  CSS (3.99 KB gzip); Alembic check clean; audits clean; review
  `docs/reviews/2026-12-23-m4-local-profiles-review.md`.
- [ ] Deferred follow-ups: password/session auth only if LAN/hosting exposure
  is approved (new ADR), profile-specific export/backup, per-profile stats.

## M4.5 — UI overhaul (Done 2026-12-24; owner-directed, after functional skeleton)

**Goal:** once the core skeleton (M0–M4) is done, give the UI a proper visual
overhaul so it looks genuinely good rather than merely functional.

- Owner note (2026-12-23): "the ui once skeleton done will need over haul to
  look good, slot in roadmap."
- [x] ADR 0010 editorial reading-room visual system: parchment/forest/gold
  palette, serif display + sans data type, full-width sticky header with
  centered inner column (static on phones), square edges everywhere after
  owner follow-up (ADR 0011 removed rounding), no framework/remote fonts/
  runtime JS effects.
- [x] Full visual pass: editorial library heading+subtitle, ledger toolbar
  (5→2→1 columns), flat catalogue list with CSS counter numbers, gold hover
  edge, print-shadow cover thumbnails, tracked metadata and sharp reading
  tags; dark forest spotlight kiosk stage with cream poster cards and
  gold-rimmed center; detail hero cover/title, metadata ledger, tinted reading
  band, serif synopsis/review; top-ruled panels, gold-left callout blocks for
  edition/profile finders/cover preview, ruled banners, flat profile/edition/
  import rows.
- [x] Accessibility: skip link to focusable `#main-content`, `aria-current`
  header styling, light-gold focus ring on dark stage, text Active/Default
  badges, existing labels/roles/reduced-motion preserved.
- [x] Verification/doc review: **50 frontend tests / 7 files** (+skip-link/
  aria-current test), lint/typecheck clean, build `index-B_uVvvn4.js` 273.69 kB
  (82.04 kB gzip) / `index-CL4wtFk7.css` 27.63 kB (6.38 kB gzip); npm audit
  clean; in-app browser smoke at 449×528 across `/`, wheel, `/books/7`,
  `/profiles`, `/books/new` (no console warnings/errors, no horizontal
  overflow, wheel bounds checked); backend unchanged (72 tests); review
  `docs/reviews/2026-12-24-m4.5-ui-overhaul-review.md`.
- [x] Owner follow-up (ADR 0011): removed all border-radius/`--radius`
  (square edges everywhere, brand mark square too); enlarged covers — list
  6×9rem desktop / 4.2×6.3rem phone, detail 11×16.5rem, wheel cards
  `clamp(12.5rem, 30vw, 19rem)` with 35rem stage and larger neighbors; added
  `src/covers.ts` `sharpCoverUrl` (Open Library S/M→L, Google Books
  http→https + zoom 1/2→3) used across list/wheel/detail/forms; **8 test files,
  54 tests** (4 covers-helper tests + wheel drag spacing update), build
  `index-D2nvDpxh.js` 274.11 kB (82.21 kB gzip) / `index-BaygA0P4.css` 26.65 kB
  (6.31 kB gzip); browser smoke confirmed computed radius `0px`, list cover
  67×101 mobile/96×144 desktop token, wheel stage 425×424 + center card 184×303
  on 449 viewport; review
  `docs/reviews/2026-12-24-m4.5-square-corners-covers-review.md`.
- [ ] Follow-ups: owner desktop visual review/tweaks after merge; full
  desktop/tablet + axe/keyboard browser pass (M5); optional visual regression
  screenshots when a browser runner is adopted.
- Guardrail: visual/polish work only; no backend/API/schema changes were made
  in this pass.

## M4.6 — MAL-style reading lists (Done 2026-12-24, owner-directed)

**Goal:** make want-to-read/completed/planning/currently-reading lists behave
like MyAnimeList, selectable from the main dashboard and remembered per
profile.

- [x] Five statuses shared across DB/API/UI (ADR 0012): `want_to_read`
  (Want to read / planning), `reading` (Currently reading), `read`
  (Completed; stored value unchanged for compatibility), `on_hold` (On hold),
  `dropped` (Dropped). Migration `0005_reading_statuses` batch-recreates
  `ck_reading_entries_status` (downgrade folds new statuses to want_to_read),
  preserving existing rows; Goodreads import mapping unchanged.
- [x] Main dashboard controls: compact **List** dropdown in library header
  controls (All books + five statuses) replaces the wide toolbar status field;
  filters list/wheel via `reading_status` + active `profile_id`; chosen list
  remembered per profile in `localStorage` (`bookshelf.libraryStatus.<id>`).
  Each catalogue row gets a compact status `<select>` (outside the book link)
  calling `PATCH reading` for the active profile, updating locally or
  refetching when a status list is active; disabled while saving with inline
  alert on error. Duplicate row summary tag removed.
- [x] Per-account persistence: reading status lives in `reading_entries`
  scoped by `profile_id`; List label shows `Completed` for `read`, detail shows
  `Completed · rating`.
- [x] Tests/docs: **74 backend tests** (+2: new statuses/filter + 0005 upgrade
  test) and **56 frontend tests / 8 files** (+2 App tests: dashboard quick
  status + List filter persistence; reading helper assertions updated); build
  `index-rC4v6OIj.js` 275.32 kB (82.48 kB gzip) /
  `index-DbW3dyOi.css` 27.45 kB (6.42 kB gzip); Alembic check clean at
  `0005_reading_statuses`; browser smoke at 449×528 (List select 148×38,
  row select 156×36, no overflow, zero console warnings); review
  `docs/reviews/2026-12-24-mal-reading-statuses-review.md`; ADR 0012.
- [ ] Follow-ups: optional Goodreads shelf→on_hold mapping, per-list counts,
  cross-device view preference with auth, wheel quick-status editing, owner
  desktop visual review.

## M4.7 — True list view (Done 2026-12-24, owner-directed)

**Goal:** owner addition: "true list, with no covers, just pure slim height
boxes with text."

- [x] Third library toggle mode `List | True list | Wheel` (ADR 0013);
  default remains List; selection session-only.
- [x] `LibraryPage` true-list branch renders `ul.true-list` with square-edged
  `li.true-list-row` slim boxes: title + author text link + compact status
  select, **no cover image/placeholder**, no synopsis/year/shelf/counter;
  inline single-line rows measured 425×38 px at 449 viewport / ~2.3rem desktop;
  same paginated 12/page fetch, Load more, filters, List dropdown and quick
  status persistence as cover List. Wheel remains separate 200-book fetch.
- [x] Tests/docs: **57 frontend tests / 8 files** (+1 App test: True list
  pressed state, 2 rows, link hrefs, no `.book-cover`, `.true-list-row`,
  status value); build `index-GTYa6Gqe.js` 275.94 kB (82.57 kB gzip) /
  `index-DjjKpat6.css` 28.86 kB (6.64 kB gzip); browser smoke rows 38px, no
  overflow, console clean; backend unchanged (74 tests); review
  `docs/reviews/2026-12-24-true-list-view-review.md`.
- [ ] Follow-ups: optional persisted view choice, optional metadata toggle if
  wanted; no backend/schema changes.

## M5 — Library organization & data completeness (In progress; approved)

**Goal:** finish the functional/data skeleton (M0–M5) before the UI rebuild:
all durable library data and core exports/backups exist and are tested.

- [x] Full Dewey call number (`dewey_number`), local collection and shelf call
  number delivered early in M2.7.
- [x] **M5.1 Home location/shelf/box (done 2026-12-24, ADR 0014):** optional
  `books.home_room`/`home_shelf`/`home_box` (migration `0006_home_location`,
  nullable String(80), whitespace-normalized, blank→null, 80-char validation,
  searchable); Add/Edit `BookForm` Home location fieldset (3-column desktop,
  stacked mobile); BookDetail **Home location** summary via
  `homeLocationSummary`; **77 backend tests / 59 frontend tests**; build
  `index-DfSFmspi.js` 277.35 kB (82.87 kB gzip) / `index-BaUzarFG.css` 29.21 kB
  (6.71 kB gzip); browser smoke `/books/new` fields + migration 0005→0006.
- [ ] Optional Dewey section seed support with attribution/licensing note;
  multiple copies/location semantics clarified.
- [x] **M5.2 Shared library tags (done 2026-12-24, ADR 0015):** migration
  `0007_tags` adds `tags`/`book_tags`; BookCreate/Update `tags` list validated
  (trim/dedupe case-insensitive, <=40 chars, <=30; 422), BookRead `tags`;
  `GET /api/books?tag=` filter + tag-aware search; `GET /api/tags` used tags;
  BookForm Tags input + BookDetail Tags + LibraryPage Tag filter; **80 backend
  tests / 61 frontend tests**; build `index-Bs2dN1co.js` 278.55 kB (83.15 kB
  gzip) / `index-CSLgt8Cn.css` 29.21 kB (6.71 kB gzip).**
- [x] **M5.3 Local cover uploads (done 2026-12-25, ADR 0016):**
  `COVERS_DIR` (`data/covers`, git-ignored) + `app/covers.py`; `POST/DELETE
  /api/books/{id}/cover` (2 MB cap, PNG/JPEG/WebP magic validation, uuid
  filenames, local file cleanup, profile-aware BookRead) and `GET
  /api/covers/{filename}` (safe regex, immutable cache); local `/api/covers/...`
  paths accepted by cover_url schema; BookDetail upload/remove UI with cache
  update/errors; **84 backend tests / 63 frontend tests**; build
  `index-BKyle6xk.js` 279.80 kB (83.46 kB gzip) / `index-Bsqu8ccd.css` 29.69 kB
  (6.78 kB gzip); live temp API smoke upload/serve/delete/404.
- [x] **M5.4 Backup/restore/export (done 2026-12-25, ADR 0017):**
  `GET /api/backup` ZIP (consistent sqlite3 online snapshot + `manifest.json`
  format `bookshelf-backup/1` + referenced local covers only); ProfilesPage
  **Download backup (ZIP)** link/privacy note; offline `scripts/restore_backup.py`
  archive/path/size/SQLite validation, refuses overwrite without `--force`,
  keeps pre-restore DB/covers copies, JSON report; **87 backend tests / 63
  frontend tests**; build `index-CHqZhXE6.js` 280.12 kB (83.57 kB gzip) /
  `index-BodwsYLE.css` 29.82 kB (6.80 kB gzip). AGENTS/docs audit + local
  skills updated; deepseek.md amendments proposed (not edited without owner).
- [x] **M5.5 Goodreads CSV export (done 2026-12-25):**
  `GET /api/export/goodreads?profile_id=` returns the active profile’s books
  as UTF-8 Goodreads Export Library CSV (23 standard columns, BOM; ratings 0
  when unrated, `YYYY/MM/DD` dates, sorted shelves/positions, review/notes,
  read count, owned copies); five Bookshelf statuses map to Goodreads’
  `to-read`/`currently-reading`/`read` (On hold/Dropped → `to-read`, ZIP backup
  stays lossless); Import page adds **Download Goodreads CSV** link + hint;
  **92 backend tests / 63 frontend tests**; build `index-xqQk0CBq.js` 280.87
  kB (83.74 kB gzip) / `index-B3Gkwbdg.css` 29.86 kB (6.81 kB gzip); includes
  profile scoping and round-trip through `/api/import/goodreads`.
- [ ] Optional Dewey section seed support/multiple copies; tag cleanup/rename;
  scheduled/off-machine backup runbook (M7).
- [ ] Keep active docs/tests/build evidence updated per increment; no release
  tagging in M5.

## M6 — UI rebuild & UX polish (Approved; owner-directed, expected longest phase)

**Goal:** rebuild/polish the frontend properly before release so the product
looks and feels finished. M4.5/M4.7 were visual passes on the functional
skeleton, not this rebuild.

- Owner direction (2026-12-24): polish/UI rebuild needed before release and is
  expected to be the longest phase; finish skeleton/data housekeeping first.
- [ ] Establish frontend architecture/design system (tokens, reusable
  components, page layouts, motion, themes) while preserving API behavior.
- [ ] Rework every screen/flow (library list/true list/wheel, book detail,
  forms, reading, import, profiles, empty/loading/error states) for visual
  quality, clarity, responsive layouts, keyboard/touch ergonomics and WCAG AA.
- [ ] Add real-browser E2E/visual regression/axe checks; desktop visual review
  with owner is part of this phase (not M7).
- Guardrail: avoid backend/data-model feature creep in M6 unless a UI need is
  approved.

## M7 — Release hardening, hosting & ops (Approved)

- **Hosting target (owner 2026-12-24):** LAN hosting on an always-on station
  PC. Real authentication/session ADR is required before exposing profiles
  beyond loopback on the LAN (current local profiles are not auth).
- [ ] Performance + full accessibility/axe audit, dependency audit, CI/release
  workflow, tag/artifacts; station-PC LAN hosting/deployment docs + SPA
  fallback; backup/restore runbook; auth ADR before any LAN/internet exposure.
- [ ] Release checklist/tag; CHANGELOG and docs finalized; owner sign-off.

## Approval log

| Date | Change | Approved by |
| --- | --- | --- |
| 2026-12-21 | Initial roadmap created from owner prompt and six clarification answers: separate worktree, SQLAlchemy + migrate data, TypeScript + plain CSS, M0+M1 first, PR flow + tracked CI, Dewey/ISBN first then Goodreads CSV; app should become a Goodreads replacement with read checklist and accounts. | Owner |
| 2026-12-22 | M2.5 ISBN lookup/covers implemented. Owner UI feedback: simpler Indigo-inspired browse, flat list without per-book bubbles, cover images, separate pages for books, single rounded-corner size with fillet seating; M2.6 added for routed book pages and UI refinement. | Owner |
| 2026-12-23 | M2.6 routed book pages and flat list polish implemented; deeper Indigo-style browse/grid exploration remains optional future polish when owner requests. | Owner (continue/go) |
| 2026-12-23 | M2.7 added from owner example (Scythe: strict DDC 813.6 vs FIC SHU/YA SHU): strict Dewey number, local collection and shelf call number, suggestion helper, collection filter; robustness/CI ruleset enforcement also completed. | Owner prompt |
| 2026-12-23 | M3 reading tracker + Goodreads CSV import implemented after owner "green, verify and continue"; M4 accounts remains next. | Owner prompt |
| 2026-12-23 | M3.5 Kiosk wheel selector added from owner prompt and four clarification answers (view toggle, wrap ring, center-select/open, all filtered up to 200). | Owner prompt |
| 2026-12-23 | M3.6 reverse title/author lookup + visual polish added from owner prompt ("name and author, get isbn for cover?", less bubbly UI, 2–6px edges, wider poster-like wheel covers). | Owner prompt |
| 2026-12-23 | M4 implemented with local profiles (no passwords, loopback-safe, ADR 0009) and per-profile reading/shelf scope; owner also directed a future UI overhaul once the skeleton is done, slotted as M4.5. | Owner prompt ("slot in roadmap. Then continue") |
| 2026-12-24 | M4.5 UI overhaul implemented (ADR 0010 editorial reading-room system across all pages, dark kiosk stage, a11y skip link/active nav, mobile browser smoke) after owner "merged, verify. Then explain what's next... and continue." | Owner prompt |
| 2026-12-24 | M4.5 owner feedback: books blurry/small, remove border-radius. Implemented square edges everywhere, larger covers (list/detail/wheel/forms), and `sharpCoverUrl` provider URL upgrade (ADR 0011). | Owner prompt |
| 2026-12-24 | M4.6 MAL-style reading lists added from owner prompt: five statuses (Want to read, Currently reading, Completed, On hold, Dropped), compact List dropdown on main dashboard, per-row quick status select, remembered per profile; migration 0005 (ADR 0012). | Owner prompt |
| 2026-12-24 | M4.7 True list view added from owner prompt ("true list, with no covers, just pure slim height boxes with text"): third view toggle with text-only slim status rows, no covers (ADR 0013). | Owner prompt |
| 2026-12-24 | Roadmap restructured before skeleton close: M5 = library organization/data completeness (In progress), M6 = full UI rebuild/UX polish (owner-directed expected longest phase), M7 = release hardening/hosting/ops; release moved after M6. | Owner prompt |
| 2026-12-24 | Owner approvals/housekeeping: delete stale merged remote branches + auto-delete head branches (enabled; 12 branches removed); LAN hosting target is always-on station PC (auth ADR required before LAN exposure); docs numbering sweep (old M5 refs map to M6/M7; covers/location/tags remain M5). | Owner prompt ("1. yes 2. yes 3. can lan host on station pc always on 4. update") |
| 2026-12-25 | M5.4 backup archive (`GET /api/backup` DB snapshot + manifest + referenced local covers) and offline `scripts/restore_backup.py` (validated/path-safe/force safety copies); AGENTS.md operational notes + tracked docs drift fixes + local skills refresh; deepseek.md amendments proposed, not edited. | Owner prompt ("Review agents.md and documentation ... tweaks as needed") |
| 2026-12-25 | PR #21 (M5.4) verified/merged; M5.5 Goodreads CSV export implemented (profile-scoped CSV endpoint + Import page download link); owner future scraper/local-import idea noted for clarifying questions, not implemented. | Owner prompt ("Rest is good, continue") |

> **Milestone numbering note (2026-12-24):** earlier dated ADRs/reviews that
> refer to "M5" for browser/axe/a11y passes, hosting, or release now map to
> **M6 (UI rebuild/UX polish)** and **M7 (release hardening/hosting/ops)**;
> M5 remains library organization/data completeness (location, tags, covers,
> backup/export, optional Dewey sections/multiple copies).
