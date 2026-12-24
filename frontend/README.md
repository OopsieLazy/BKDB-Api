# Bookshelf frontend

React 19 + Vite + strict TypeScript + plain CSS design tokens.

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
| `/` | Library list: search, author/Dewey/collection filters, Load more, flat cover rows |
| `/books/new` | Add book with ISBN lookup, cover preview, DDC/collection/shelf fields |
| `/books/:id` | Book detail (deep links fetch `GET /api/books/{id}`) |
| `/books/:id/edit` | Edit book |
| unknown | Not-found page with link home |

## Checks

| Command | Purpose |
| --- | --- |
| `npm run lint` | Oxlint |
| `npm run typecheck` | TypeScript strict check (`tsc --noEmit`) |
| `npm run test` | Vitest + Testing Library (30 tests) |
| `npm run build` | Type check + production build into `dist/` |

## Layout

- `src/api.ts` — all fetch calls (books, authors, Dewey, ISBN lookup, error parsing)
- `src/types.ts` — shared API types mirroring `app/schemas.py`
- `src/shelving.ts` — collection options, call-code suggestion, DDC division mapping, list shelf summary
- `src/router.ts` — typed `parseRoute` + navigation context
- `src/App.tsx` — route state/`popstate`, metadata load, session book cache, notices
- `src/components/AppLink.tsx` — real anchors with modified-click/new-tab support
- `src/hooks/useBook.ts` — cache-first deep-link loader with abort/retry
- `src/pages/` — `LibraryPage`, `NewBookPage`, `BookPage`, `BookEditPage`, `NotFoundPage`
- `src/components/BookForm.tsx` — accessible Add/Edit form with ISBN lookup, cover preview, validation
- `src/components/BookDetail.tsx` — cover fallback, metadata, synopsis, confirmed delete
- `src/styles.css` — one `--radius` token, flat list rows, responsive/reduced-motion rules
- `src/**/*.test.ts(x)` — API, router, and App route-flow tests (mocked fetch/API per test)
