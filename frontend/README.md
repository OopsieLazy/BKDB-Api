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

## Checks

| Command | Purpose |
| --- | --- |
| `npm run lint` | Oxlint |
| `npm run typecheck` | TypeScript strict check (`tsc --noEmit`) |
| `npm run test` | Vitest + Testing Library (20 tests) |
| `npm run build` | Type check + production build into `dist/` |

## Layout

- `src/api.ts` — all fetch calls (books, authors, Dewey, ISBN lookup, error parsing)
- `src/types.ts` — shared API types mirroring `app/schemas.py`
- `src/App.tsx` — library loading, search/filter state, load-more pagination, list + detail panel
- `src/components/BookForm.tsx` — accessible Add/Edit form with ISBN lookup, cover preview, validation
- `src/components/BookDetail.tsx` — cover, metadata, synopsis, confirmed delete
- `src/styles.css` — one `--radius` token, flat list rows with cover thumbnails, responsive/reduced-motion rules
- `src/**/*.test.ts(x)` — API and UI tests (mocked fetch/API per test)

## UI direction (M2.5+)

Keep the library flatter: one bordered list with cover thumbnails and no
per-book bubble; single rounded-corner size. M2.6 moves book details to routed
`/books/:id` pages.
