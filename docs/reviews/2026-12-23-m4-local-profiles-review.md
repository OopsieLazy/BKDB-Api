# Senior-developer review — M4 local profiles

- **Date:** 2026-12-23
- **Scope:** Local profiles CRUD, `profile_id` scoping on book/reading/import
  requests, per-profile serialization/filtering/backfill, Goodreads import
  targeting, `/profiles` management page, header switcher, localStorage
  selection, ADR 0009.
- **Verdict:** **Approved.** Reading entries and shelves are isolated per
  profile while the catalogue remains canonical; local-profile security limits
  are explicit; gates are green.

## Findings / resolutions

| Area | Finding/risk | Resolution |
| --- | --- | --- |
| Isolation correctness | M3 hardcoded default profile in list filter, serialization, update, and import; switching profiles could show another profile's state. | `profile_id` query param (default 1) validated by shared `ProfileId` dependency (unknown 404, <1 422); `BookRead.from_book` chooses the selected entry; `reading_status` filter scoped; reading patch and Goodreads import target selected profile; shelves already unique per profile. |
| New data consistency | A new profile would have no entries for existing books; a new book/import would have entries only for the default profile. | Profile creation backfills `want_to_read` entries for every existing book; book creation/import create entries for every profile; test covers existing/new books and re-import. |
| Delete behavior | Deleting a profile must not delete shared books or other profiles and must not leave orphan shelves/entries. | Default profile protected (409, rename allowed); custom delete cascades profile shelves/entries/join rows; DB-count test verifies only deleted profile's data goes and books/other profile remain. |
| API semantics | New endpoints need consistent status codes/validation/duplicate handling. | List 200, create 201, rename 200, delete 204, missing 404, duplicate/blank/overlong 422, default delete 409; case-insensitive name uniqueness; Pydantic validation. |
| Schema/migrations | Avoid unnecessary migration churn. | M3 `0004_reading_tracker` already has all profile/shelf/reading tables; M4 adds no migration; `alembic check` confirms no drift. |
| Security/privacy | Local profiles are not auth; silently implying safety for LAN exposure would be misleading. | ADR/docs/UI state no passwords, localhost-only trust, no LAN/internet exposure without a future auth ADR; CORS allowlist retained; localStorage stores only profile id (not a token); no secrets. |
| Transactions | Profile backfill/rename/delete and import rows must not leave partial state. | Profile creation/backfill commits as one transaction; import row rollback remains per-row; delete cascade verified in tests. |
| Frontend state/cache | Cached books from old profile could display stale reading data after switch. | Switching clears `bookCache` and remounts library/book/edit/reading pages via profile-keyed `key`; API calls pass `profileId` for list/get/create/update/reading/import; active id validated against server list on load. |
| Accessibility/UX | Profile switcher and destructive profile action need labels/confirmations/text badges. | Labeled select, `Profiles` route link, Active/Default text badges (not color-only), two-step delete confirmation, default has no delete control, inline validation/status/error alerts, responsive CSS with existing 4px tokens. |
| Testing | Per-profile isolation and cascade can regress silently. | Added 4 backend test functions (72 total) and frontend API/App/router assertions (49 total) covering CRUD, validation, isolation, filters, import, delete cascade, header switch, `/profiles` flows. |
| Scope/roadmap | Owner noted the UI will need an overhaul after the skeleton is done. | Added **M4.5 UI overhaul** to ROADMAP as owner-directed future milestone after M0–M4 functional skeleton. |

## Verification evidence

- Backend: `ruff check .` clean; `ruff format --check .` clean; `pytest` →
  **72 passed**; `pip_audit -r requirements.txt` clean; temp DB Alembic
  upgrade + `alembic check` → no new upgrade operations, head
  `0004_reading_tracker`.
- Frontend (Node 22.24.0): `npm run lint` clean; `npm run typecheck` clean;
  `npm run test` → **7 files, 49 tests passed**; `npm run build` →
  `index-Ceq2cLKx.js` 273.21 kB (81.91 kB gzip), `index-Cb5x_NT-.css` 16.80 kB
  (3.99 kB gzip), HTML 0.62 kB (0.38 kB gzip); `npm audit --omit=dev` → 0
  vulnerabilities.
- Live API smoke on a temp copy of `test-library.db`: initial profiles `Owner`;
  create `Smoke Reader` (201); profile 2 saw 7 books all `want_to_read`; PATCH
  profile 2 reading to `read`/5/`favorites` left profile 1 `want_to_read`;
  profile 2 `reading_status=read` returned the book; delete profile 2 (204)
  removed it; deleted-profile lookup 404; default-profile delete 409.

## Not verified / remaining limits

- Real-browser visual/accessibility/axe pass not run yet (planned UI overhaul
  M4.5/M5); jsdom tests cover behavior only.
- Local profiles are not authentication; no password/session protection for
  LAN/internet exposure by design. A future ADR is required before remote use.
- Concurrency/race duplicate profile names not stress-tested (single local
  SQLite writer); case-insensitive uniqueness is enforced in app code, not a
  DB NOCASE index.
- `localStorage` selection doesn't sync across tabs; profile creation backfill
  and book list eager-load readings scale for a home library, not huge shared
  multi-tenant datasets.
- Goodreads import/lookup live-provider smoke not re-run for M4 (existing
  mocked coverage; provider code unchanged).
