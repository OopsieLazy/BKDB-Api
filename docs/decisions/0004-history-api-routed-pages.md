# ADR 0004 — History API routed pages without a routing dependency

- **Status:** Accepted
- **Date:** 2026-12-23
- **Deciders:** Owner, Agent
- **Related:** M2.6 roadmap, ADR 0002 frontend foundation, ADR 0003 covers

## Context

M2.6 moves book details, adding, and editing out of the right-hand panel onto
separate pages with real URLs (`/books/:id`, `/books/new`, `/books/:id/edit`)
so books can be bookmarked, opened in new tabs, and reached with browser
back/forward. The app has only five route shapes and no nested layouts, auth
guards, or loaders yet. Adding React Router would increase the bundle and add a
runtime dependency for a very small route table. Book metadata is already
fetched in `App`, so detail pages can render instantly when navigated from the
library list, while deep links still need a fetch.

## Decision

Use a tiny typed client router in `frontend/src/router.ts`:
- `parseRoute(pathname)` maps `/`, `/books/new`, `/books/:id`,
  `/books/:id/edit`, and everything else to `not-found`.
- `App` keeps `pathname` state, updates it on `popstate`, and exposes a
  `NavigationContext` `navigate(to)` that calls `history.pushState`.
- `AppLink` renders a real `<a href>` for each destination; plain left-clicks
  call `e.preventDefault()` and use the in-app router, while modifier/right
  clicks keep normal browser new-tab behavior.
- `App` keeps a small book cache (`Map<number, Book>`) seeded when a list row,
  add, or edit result is known; `useBook` uses the cached book immediately or
  fetches `GET /api/books/{id}` for deep links, with abort handling and retry.
- After create/update/delete the app navigates to `/books/:id` or `/` and shows
  a polite notice. Routes are separated into `pages/` components.
- Hosting must serve the SPA `index.html` for non-`/api` paths (Vite dev
  already does; FastAPI production static hosting in M5 must do the same).

## Options considered

| Option | Pros | Cons | Why not chosen |
| --- | --- | --- | --- |
| React Router | Standard API, loaders, nested routes | Extra runtime dep and bundle for 5 tiny routes; overkill now | No router features needed yet |
| Hash routes (`#/books/1`) | No server fallback needed | Less clean URLs, worse shareability/SEO | Real paths requested |
| History API + `AppLink` (chosen) | Zero new deps, real links/new-tab/back-forward, tiny typed router | We maintain parse/navigation ourselves; need SPA fallback | Fits scope and "avoid unnecessary dependencies" |

## Consequences

- **Positive:** real URLs for books/add/edit, browser back/forward works,
  deep links load through `/api/books/{id}`, list rows are semantic links
  (open in new tab works), cover fallbacks and accessible loading/error states
  remain, no new runtime dependency.
- **Negative / trade-offs:** custom router must be extended carefully if nested
  layouts/query-state routes arrive; no scroll restoration; server hosting must
  fall back to `index.html` for unknown non-API paths; Vite base paths will
  matter if hosted under a subpath later.
- **Follow-ups / owners:** M5 static hosting fallback/relative base; revisit
  React Router if route count/layout/loaders grow.
- **Revisit when:** authenticated layouts, nested settings pages, or code
  splitting per route become necessary.

## Verification

- `parseRoute` unit tests cover every route and invalid ids/paths.
- App tests cover list links, detail/edit/new pages, deep-link fetch, deep-link
  retry, create/edit/delete navigation, browser `popstate`, not-found page, and
  cover `onError` fallback.
- Frontend gate passes: strict `tsc --noEmit`, oxlint clean, **26 Vitest
  tests**, production build 75.02 KB gzip JS / 2.74 KB gzip CSS.
