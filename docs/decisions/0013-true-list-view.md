# ADR 0013 — Text-only "True list" library view

- **Status:** Accepted
- **Date:** 2026-12-24
- **Deciders:** Owner, Agent
- **Related:** ADR 0010/0011 visual system, ADR 0012 MAL lists, M4.7 request

## Context

Owner request after M4.6: "addition: true list, with no covers, just pure slim
height boxes with text."

The existing **List** view intentionally keeps large covers, metadata and
reading select for a bookish catalogue; **Wheel** is the visual kiosk. Neither
offers a dense text-only scan of the whole library for quick browsing or
maintenance.

## Decision

Add a third library view mode **True list** beside `List` and `Wheel`:

- **Toggle:** `List | True list | Wheel` in the existing segmented control;
  default remains `List`; view mode is session state (not persisted).
- **Rendering:** `LibraryPage` renders a `ul.true-list` of `li.true-list-row`
  boxes. Each box contains only text: title (serif) + author (muted) as the
  link to `/books/:id`, plus the compact status `<select>` (same per-profile
  `updateReading` quick status behavior as M4.6). No cover image, no cover
  placeholder/division code, no year/shelf/synopsis/row counter.
- **Density:** slim single-line rows on desktop (`min-height: 2.3rem`, ~38px
  including border/padding) and inline compact rows on phones (~38px measured),
  separated by small gaps so each book is a bordered text box with square
  edges. Long titles/authors truncate with ellipsis; status select ~7.15rem on
  phones / 9rem on desktop.
- **Behavior:** True list uses the same paginated query as List (12/page + Load
  more) and the same compact List status dropdown, search/filter toolbar,
  quick status save, and error handling; Wheel remains separate 200-book
  fetch. No backend/API/schema changes.
- **No dependency/new assets:** CSS + LibraryPage rendering only; square
  4px-free editorial tokens reused.

## Options considered

| Option | Pros | Cons | Why not chosen |
| --- | --- | --- | --- |
| Third view mode "True list" with text-only slim boxes (chosen) | Preserves covers for visual browse while adding a dense scan view; no backend changes; reuses status quick select | One more toggle state/branch; view choice not persisted | Chosen |
| Replace existing List with text-only rows | Fewer modes | Removes the cover catalogue owner asked to make larger/sharper in M4.5 | Rejected |
| Use a table with columns (title/author/year/status) | Dense admin-like overview | Header/columns add height/visual noise; owner asked pure slim boxes with text | Rejected |
| Virtualized list/grid | Scales huge libraries | Dependency/complexity not needed for local library (12/page) | Rejected |

## Consequences

- **Positive:** owner can skim the library as a compact wall of text boxes
  without covers; status still editable in place per profile; search/filters/
  list dropdown work identically; no extra dependencies or backend changes.
- **Negative / trade-offs:** three view buttons take slightly more header
  width on small screens; true-list boxes truncate long titles/authors on
  narrow phones; view choice resets to List on reload; CSS adds ~0.2 KB gzip.
- **Follow-ups:** optional persisted view choice, show year/shelf metadata
  toggle if wanted, virtualization only if library grows very large.

## Verification

- Frontend: lint/typecheck clean, **8 files / 57 tests passed** (new test
  switches to True list, asserts 2 rows, link hrefs, no `.book-cover`, slim
  `.true-list-row`, and status select value); build
  `index-GTYa6Gqe.js` 275.94 kB (82.57 kB gzip), `index-DjjKpat6.css` 28.86 kB
  (6.64 kB gzip), HTML 0.38 kB gzip; `npm audit` clean.
- Browser smoke (449×528): True list rows measured **38 px high × 425 px wide**
  (7 books), no covers inside true list, no horizontal overflow, toggle
  pressed state `True list`, console warnings empty.
- Backend unchanged: ruff check/format clean, **74 tests passed**, `pip_audit`
  clean.
