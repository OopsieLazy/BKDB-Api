# Senior-developer review — M2 React + TypeScript frontend foundation

- **Date:** 2026-12-22
- **Scope:** migrate `frontend/` from the default Vite JSX counter scaffold to
  React 19 + Vite 8 + strict TypeScript + plain CSS design tokens; typed API
  client; Library list/search/author/Dewey filters; "Load more" pagination via
  `skip`/`limit`; Add/Edit form; book detail and confirmed delete;
  loading/empty/error/retry states; 18 Vitest/Testing Library tests; Vite dev
  `/api` proxy; docs/roadmap/ADR/review updates.
- **Verdict:** **Approved.** The UI is usable against the real M1 API, all
  gates pass locally, and the proxy was verified live.

## Findings / resolutions

| Area | Finding/risk | Resolution |
| --- | --- | --- |
| Stale Vite config | A leftover `vite.config.js` from the scaffold was still present alongside the new `vite.config.ts`; Vite dev loaded the JS file, so the `/api` proxy was missing and API requests got Vite's 404/fallback. | Removed `vite.config.js`; verified live Vite dev proxy forwards `/api/dewey` (200), `POST /api/books` (201), and `GET /api/books?search=proxy` (200, returns created book) to uvicorn. |
| Abort handling | `DOMException` with `name === 'AbortError'` was not always `instanceof Error` in jsdom, so cancelled list loads were wrapped as "Could not reach" errors. | `isAbortError` checks object shape/name; API test asserts abort errors are rethrown unchanged. |
| Effect warnings / race safety | Synchronous `setState` calls inside effects triggered oxlint `react(set-state-in-effect)` warnings, and selection could linger when a filter hid the selected book. | Loading/error state moves to event handlers/retry buttons; filters clear selection at the point of change; effects only fetch and resolve async results. Lint is warning-free. |
| Pagination | Roadmap lists pagination; API returns a plain list without a total count. | Added "Load more" flow: fetch `PAGE_SIZE + 1` (13) rows, show 12, keep the extra only as a `hasMore` signal; fetch next page with `skip=books.length`; dedupe by id; abort/reset on filter changes; test creates 13 books and loads page 2. |
| API error UX | FastAPI sends both string `detail` and validation arrays; raw display would be confusing. | `src/api.ts` normalizes 422 arrays (`title: String should have at least 1 character`), string details, 404s, network failure, and 204 responses; tested. |
| Accessibility | Interactive cards, forms, and destructive delete need keyboard/screen-reader support. | Semantic buttons with `aria-pressed`, labelled form controls with `aria-invalid`/`aria-describedby`, `role="alert"` errors, polite live notice, inline confirm group for delete, visible focus rings, AA contrast tokens, reduced-motion rule. |
| Tests | UI and API behavior could regress without coverage. | 10 API tests + 8 App tests cover lists/search/filter/clear, add validation/create, server error draft preservation, edit, delete confirmation, Load more pagination, load error/retry, and API error shapes (18 total). |
| Test duplicates | Card text duplicates detail text and two "Clear filters" buttons exist in the empty state. | Tests scope assertions to the semantic article/search form instead of weakening queries. |
| Scope / deps | Need strict TS/tests without ballooning runtime dependencies. | Only React/React DOM are runtime deps; dev adds TypeScript, Vitest, jsdom, Testing Library. Build is 73.45 KB gzip JS / 2.63 KB gzip CSS / 0.38 KB HTML. |

## Verification evidence (run in `frontend/`, 2026-12-22)

- `npm install` → 0 vulnerabilities reported.
- `npm run typecheck` (`tsc --noEmit`, strict) → clean.
- `npm run lint` (`oxlint`) → clean, no warnings.
- `npm run test` (`vitest run`) → **2 files, 18 tests passed**.
- `npm run build` (`tsc --noEmit && vite build`) → success:
  - `dist/index.html` 0.62 kB | gzip 0.38 kB
  - `dist/assets/index-C2DcCDbv.css` 8.84 kB | gzip 2.63 kB
  - `dist/assets/index-DkST2v5y.js` 236.68 kB | gzip 73.45 kB
- Live smoke (throwaway DB in `%TEMP%`, backend uvicorn `127.0.0.1:8000`,
  Vite dev `127.0.0.1:5174`):
  - Vite served `/` HTML (200) and transformed `/src/main.tsx` (200).
  - Backend access log confirmed proxied requests: `GET /api/dewey` 200,
    `POST /api/books` 201 (created through proxy), `GET /api/books?search=proxy`
    200 returning the created book; `/api/dewey` contained 100 divisions.
  - Both processes stopped after the smoke; no repo DB created.

## Not verified / remaining limits

- No real-browser visual/keyboard/axe pass was run in this chunk (automation
  libraries were not added); responsive CSS and contrast follow the tokens, but
  a manual browser pass is recommended.
- The "Load more" count label shows loaded books (`Showing 12 books`) rather
  than a total because the API has no count endpoint yet; previous-page
  navigation is not implemented (append-only pagination).
- No cover/ISBN UI yet (M2.5); backend does not serve the built `dist/` yet
  (hosting step M5).
- GitHub CI frontend job will now run on this PR (previously skipped because
  `frontend/package.json` was not tracked); confirm green remotely.
