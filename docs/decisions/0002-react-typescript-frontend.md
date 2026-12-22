# ADR 0002 — React + strict TypeScript frontend foundation

- **Status:** Accepted
- **Date:** 2026-12-22
- **Deciders:** Owner, Agent
- **Related:** M2 roadmap, ADR 0001, `docs/STYLE.md`, `frontend/`

## Context

The repository contained a default Vite + React JavaScript counter scaffold
(`frontend/`) with no real UI, no TypeScript, no tests, and no API wiring. The
owner chose (2026-12-21 clarification): React 19 + Vite + **strict TypeScript**
+ **plain CSS design tokens**, matching Ularis's standards. M2 needs a usable
home-library interface for the existing `/api` backend: list/search/filter,
add, detail, edit, delete, with accessibility and tests, while staying small
and readable for human maintenance.

## Decision

Build `frontend/` with React 19 + Vite 8 + strict TypeScript (`tsc --noEmit`),
plain CSS using custom properties, and no router or global state library yet.
All backend calls live in `src/api.ts` (shared FastAPI error parsing, typed
methods); components never call `fetch` directly. Vite proxies `/api` to
`http://127.0.0.1:8000` in development. State stays local to `App` with typed
props; async list loads use `AbortController` and ignore abort errors. Forms
use plain labels, inline validation, disabled saving state, and server error
messages; delete requires an explicit inline confirmation. Tests use Vitest +
Testing Library + jsdom (API module via mocked fetch; App via mocked API
module). Linting stays with the existing oxlint setup and the CI frontend job
runs lint, typecheck, test, and build once `frontend/package.json` is tracked.

## Options considered

| Option | Pros | Cons | Why not chosen |
| --- | --- | --- | --- |
| JSX + plain CSS (keep existing scaffold) | Smallest migration | No type safety on API/JSON shapes; weaker maintainability | Owner selected strict TS + plain CSS |
| JSX + Tailwind (HTML explainer snippet) | Quick styling, familiar utility classes | Adds Tailwind dependency/build config; inconsistent with chosen design-token CSS | Owner selected plain CSS |
| React + strict TS + plain CSS (chosen) | Typed API contract, accessible custom design, no UI framework dependency, small bundle (73.45 KB gzip JS) | A little more manual CSS/TS setup | Chosen |
| Add router + state library now | Scales to multi-page future | Not needed for single-panel M2; more dependencies and surface | Revisit when M3 adds multiple views |

## Consequences

- **Positive:** typed API shapes mirror `app/schemas.py`; one API module makes
  errors consistent; filters reload through the API; accessible labels,
  states, focus styles, reduced-motion support; all UI behavior tested.
- **Negative / trade-offs:** Vite dev proxy is required for local browser dev
  (production hosting must serve the built `dist/` and API on one origin, or
  configure CORS); pagination is a simple "Load more" flow using `skip`/`limit`
  with one extra row to detect more pages (no total count endpoint yet); no
  cover images/ISBN yet (M2.5).
- **Follow-ups / owners:** M2.5 ISBN lookup + cover display; M3 reading status,
  shelves, Goodreads CSV import; revisit router if navigation grows; add
  browser/axe accessibility pass during M5 hardening.
- **Revisit when:** the UI needs multiple pages/deep links, shared state across
  many features, or a design system beyond plain CSS tokens.

## Verification

- `npm run typecheck` (strict TS), `npm run lint` (oxlint, no warnings),
  `npm run test` (18 tests), `npm run build` (production output) all pass.
- Live smoke with FastAPI + Vite dev server confirmed `/api` proxy requests
  arrive at the backend and the app shell/module loads.
