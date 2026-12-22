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
`http://127.0.0.1:8000` (see `vite.config.ts`).

## Checks

| Command | Purpose |
| --- | --- |
| `npm run lint` | Oxlint |
| `npm run typecheck` | TypeScript strict check (`tsc --noEmit`) |
| `npm run test` | Vitest + Testing Library |
| `npm run build` | Type check + production build into `dist/` |

## Layout

- `src/api.ts` — all fetch calls, query strings, and FastAPI error parsing
- `src/types.ts` — shared API types mirroring `app/schemas.py`
- `src/App.tsx` — library loading, search/filter state, add/edit/delete panel
- `src/components/BookForm.tsx` — accessible shared Add/Edit form
- `src/components/BookDetail.tsx` — book details with confirmed delete
- `src/styles.css` — design tokens, layout, responsive and reduced-motion rules
- `src/**/*.test.ts(x)` — API and UI tests (fresh mocked fetch per test)
