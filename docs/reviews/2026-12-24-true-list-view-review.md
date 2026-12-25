# Senior-developer review — M4.7 True list view (text-only slim boxes)

- **Date:** 2026-12-24
- **Scope:** Owner addition "true list, with no covers, just pure slim height
  boxes with text": third library view mode beside List and Wheel.
- **Verdict:** **Approved.** Adds the requested dense text-only view without
  disturbing cover list, wheel, MAL lists/status persistence, or backend.

## Findings / resolutions

| Area | Finding/risk | Resolution |
| --- | --- | --- |
| Request fidelity | Existing List keeps covers and metadata; owner wants no covers, pure slim text boxes. | Added `true-list` mode rendering `ul.true-list` / `li.true-list-row` with only title + author text and the compact status select; no cover img/placeholder, no synopsis/counter/year/shelf lines. Square-edged bordered boxes with ~0.35rem gap. |
| Density/responsive | Desktop rows should be slim; phones could wrap into tall two-line rows. | Desktop `.true-list-row` min-height 2.3rem, single line with ellipsis; phone overrides keep inline title+author with smaller fonts and 1.85rem select, measured 38px tall at 425px width. Long titles/authors truncate cleanly. |
| Interaction parity | True list must still allow filters, List status dropdown, Load more, opening books, and quick status changes. | Uses same paginated fetch/effect as List (12/page + Load more), same header List filter, same AppLink open/cache behavior, same `renderStatusSelect` helper and `PATCH reading` per active profile; no duplicate state/logic. Wheel stays 200-book special case. |
| Markup/a11y | Avoid nested interactive controls and duplicate IDs; accessible link names and labels. | `AppLink` contains text only; status `<select>` is sibling with unique `aria-label="Status for <title>"` and id; existing label styling; toggle uses existing `aria-pressed` group; no covers means no missing alt/fallback issues. |
| Scope/risk | Avoid backend/API/dependency changes during a visual addition. | Frontend-only `LibraryPage.tsx` + `styles.css` + one App test. No backend, migration, API, or package changes. |
| Testing | New view mode needs render/state coverage. | Added App test that starts in cover list (`.book-cover` present), clicks **True list**, checks `aria-pressed`, 2 list rows, link hrefs, no `.book-cover` in rendered list, `.true-list-row` present, and status select intact. 57 tests across 8 files pass. |

## Verification evidence

- Frontend (Node 22.24.0): `npm run lint` clean; `npm run typecheck` clean;
  `npm run test` → **8 files, 57 tests passed**; `npm run build` →
  `index-GTYa6Gqe.js` 275.94 kB (82.57 kB gzip), `index-DjjKpat6.css` 28.86 kB
  (6.64 kB gzip), HTML 0.62 kB (0.38 kB gzip); `npm audit --omit=dev` → 0
  vulnerabilities.
- Backend unchanged: `ruff check .` clean; `ruff format --check .` 81 files;
  `pytest` → **74 passed**; `pip_audit -r requirements.txt` clean.
- Browser smoke (449×528 dev app with `test-library.db`): clicked **True list**;
  7 boxes measured **425×38 px**, no `.book-cover` inside the true list, no
  horizontal overflow (`scrollWidth === clientWidth === 449`), toggle states
  List=false / True list=true / Wheel=false, console warnings empty. Screenshot
  inspected: slim bordered text boxes with title, author, and status select.

## Not verified / remaining limits

- Desktop (~1280px) view not screenshot-verified (native viewport 449×528);
  desktop CSS is single-line ~2.3rem min-height.
- View mode isn't persisted across reloads (defaults to List); long titles/
  authors truncate with ellipsis on narrow phones; full axe/keyboard audit
  remains M5.
