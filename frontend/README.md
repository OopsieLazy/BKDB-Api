# Bookshelf frontend

React 19 + Vite + strict TypeScript + plain CSS design tokens.
Requires Node **22.22.2+** (`.nvmrc` in repo root).

## Run locally

Start the FastAPI backend from the repository root first:

```powershell
uvicorn app.main:app --reload
```

Then in this folder:

```powershell
npm install
npm run dev
```

Vite runs at <http://localhost:5173> and proxies `/api` to
`http://127.0.0.1:8000` (see the single `vite.config.ts`; do not keep a
`vite.config.js` beside it).

## Routes

| URL | Page |
| --- | --- |
| `/` | Library: List | True list | Wheel toggle; compact List status dropdown (All books/Want to read/Currently reading/Completed/On hold/Dropped, remembered per profile); quick per-row status select; search/author/Dewey/collection filters; cover list or text-only slim true list or 3D cover wheel |
| `/books/new` | Add book with ISBN lookup, title/author edition finder, cover preview, DDC/collection/shelf fields |
| `/books/:id` | Book detail (deep links fetch `GET /api/books/{id}` for active profile) |
| `/books/:id/edit` | Edit book |
| `/books/:id/reading` | Reading tracker for active profile: status/rating/dates/progress/shelves/review |
| `/import` | Goodreads CSV preview + import into active profile |
| `/profiles` | Local profiles: create/switch/rename/delete (default protected); Download backup (ZIP) |
| unknown | Not-found page with link home |

## Checks

| Command | Purpose |
| --- | --- |
| `npm run lint` | Oxlint |
| `npm run typecheck` | TypeScript strict check (`tsc --noEmit`) |
| `npm run test` | Vitest + Testing Library (63 tests) |
| `npm run build` | Type check + production build into `dist/` |

## Layout

- `src/api.ts` — all fetch calls (books, authors, Dewey, profiles, tags, ISBN/title lookup, covers, reading/import, error parsing)
- `src/types.ts` — shared API types mirroring `app/schemas.py`
- `src/covers.ts` — `sharpCoverUrl`: upgrade Open Library S/M→L and Google Books http/zoom thumbnails for crisp display
- `src/shelving.ts` — collection options, call-code suggestion, DDC division mapping, list shelf summary
- `src/reading.ts` — MAL-like status labels/options, `isReadingStatus`, shelves input parsing, list reading summary
- `src/wheel.ts` — circular offset/wrap helpers and visible-wheel index window
- `src/components/WheelSelector.tsx` — round 3D cover wheel with drag/inertia/snap, keyboard/Previous/Next/Open and fallback cover
- `src/router.ts` — typed `parseRoute` + navigation context
- `src/App.tsx` — route state/`popstate`, metadata/profile load, active profile persistence, header switcher, session book cache, notices
- `src/components/AppLink.tsx` — real anchors with modified-click/new-tab support
- `src/hooks/useBook.ts` — cache-first deep-link loader with abort/retry (profile-aware)
- `src/pages/` — `LibraryPage`, `NewBookPage`, `BookPage`, `BookEditPage`, `ReadingPage`, `ImportPage`, `ProfilesPage`, `NotFoundPage`
- `src/components/BookForm.tsx` — accessible Add/Edit form with ISBN + title/author edition lookup, cover preview, validation
- `src/components/BookDetail.tsx` — cover fallback, metadata, synopsis, confirmed delete
- `src/styles.css` — editorial reading-room tokens (ADR 0010/0011): square edges everywhere (no border-radius), flat numbered list rows with large covers, dark spotlight wheel stage with large poster cards, gold-left callout blocks, profile rows, responsive/reduced-motion rules
- `src/**/*.test.ts(x)` — API, router, and App route-flow tests (mocked fetch/API per test)
