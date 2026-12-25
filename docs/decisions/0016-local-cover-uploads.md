# ADR 0016 — Local cover uploads and serving

- **Status:** Accepted
- **Date:** 2026-12-25
- **Deciders:** Owner, Agent
- **Related:** ADR 0003 ISBN/covers, M5 library organization/data completeness

## Context

Books currently store a hotlinked provider `cover_url` (Open Library/Google
Books), which depends on external availability and can be low-resolution or
missing for user photos/library scans. M5 calls for cover upload / local cache
with size and type validation. Hosting is later planned on an always-on LAN
station (M7), so local cover files must stay inside a safe configured
directory, be served only by generated filenames, and remain outside git.

## Decision

Add owner-uploaded local covers with strict validation and local serving (no
new dependency, no schema migration — `books.cover_url` String(500) already
exists):

- **Storage:** `settings.covers_dir` (`Path`, env `COVERS_DIR`, default
  `data/covers`, git-ignored via `data/`). Files named
  `book-<id>-<uuid>.<ext>` only; directory created lazily.
- **Validation:** max **2 MB** (413), non-empty (422); type detected by magic
  bytes only — JPEG (`FF D8 FF`), PNG signature, WebP (`RIFF...WEBP`) — stored
  extension chosen from content, not user filename/Content-Type; unsupported
  data 422. Upload reads at most `MAX+1` bytes.
- **API (`app/routers/covers.py`):**
  - `POST /api/books/{book_id}/cover` (multipart `file`, `profile_id` query
    dependency) saves file, sets `books.cover_url = /api/covers/<filename>`,
    deletes previous local file if applicable, returns `BookRead` for active
    profile.
  - `DELETE /api/books/{book_id}/cover` clears `cover_url`, deletes local file
    if it was local, returns `BookRead`; remote provider URLs are cleared but
    never fetched/deleted.
  - `GET /api/covers/{filename}` serves `FileResponse` with proper image MIME
    and `Cache-Control: public, max-age=31536000, immutable`; only strict
    generated filename regex inside `covers_dir` resolves, otherwise 404
    (path traversal/other extensions/missing files rejected).
- **Schema/service:** `app/covers.py` holds size limit, magic detection, save,
  resolve, delete helpers. `_check_cover_url` now accepts either `http(s)` URLs
  or strict local `/api/covers/<generated>.<jpg|jpeg|png|webp>` paths; existing
  BookForm edit submissions with a local cover URL remain valid. `crud.update_book_cover`
  commits and returns eagerly loaded book.
- **Frontend:** `uploadCover(bookId, file, profileId?)` (FormData POST) and
  `deleteCover(bookId, profileId?)`; BookPage handlers update the session book
  cache via `onBookLoaded`. BookDetail adds a gold-left **Upload cover** block:
  file input (`PNG, JPEG, WebP; max 2 MB`), optional **Remove uploaded cover**
  button for `/api/covers/...`, busy/disabled state, inline alert errors.
  `sharpCoverUrl` leaves relative local paths unchanged; cover fallback works.
- **No auth/exposure change:** local writes are local-profile scoped only for
  returned reading data; catalogue cover is shared metadata; LAN hosting/auth
  remains M7.

## Options considered

| Option | Pros | Cons | Why not chosen |
| --- | --- | --- | --- |
| Local upload + validated serving (chosen) | Offline/local files, safe magic/size checks, no dependency/schema change, works with book metadata | Adds filesystem dir/config/backup needs; no image resizing/thumbnails | Chosen |
| Cache remote provider URLs server-side automatically | Removes hotlink dependency for lookups | Needs SSRF-safe fetch/refresh policy for arbitrary stored cover URLs, larger scope | Deferred; manual upload covers user images now |
| Store image bytes in SQLite | Single-file backup | Bloat DB, harder serving/caching, contradictory "cover bytes never in SQLite" rule | Rejected |
| Add Pillow for validation/resizing | Rich image checks/thumbnails | New runtime dependency/security surface | Not needed for magic/size checks; original images can be recommended sizes |

## Consequences

- **Positive:** owner can upload a sharp local cover (photo/scan) independent of
  provider links; strict size/type/path rules; cache headers; replacing/removing
  cleans old local files; existing remote covers and BookForm edit flow remain
  compatible; no dependency/migration.
- **Negative / trade-offs:** no server-side resizing/compression or EXIF
  stripping (user should upload reasonable images; 2 MB cap); uploaded files
  live outside SQLite and must be included in backups (M5 backup/restore + M7
  runbook); uploading only on BookDetail (not Add form before save); file-level
  concurrency not locked beyond uuid names; orphaned files possible if DB
  commit fails after write (rare; upload route writes then commits; future
  cleanup job).
- **Follow-ups:** backup/restore must include `data/covers`; cover upload on
  Add form/import/CSV cover source; optional image resizing/thumbnails;
  local-cover flag/cleanup for orphans; M6 UI rebuild should polish upload UX.

## Verification

- Backend: **84 tests passed** (new 4 cover tests: upload/serve/patch-relative/
  replace/delete, invalid/oversize/safe filename/PATCH traversal rejection,
  profile-scoped response, configured directory storage); ruff check/format
  clean (95 files); Alembic temp `upgrade head` + `check` clean at `0007_tags`;
  `pip_audit` clean.
- Live API smoke on temp DB/covers dir: POST PNG 200 `/api/covers/book-1-...png`,
  GET 200 `image/png` matching bytes + immutable cache header, DELETE 200
  `cover_url: null`, old URL 404.
- Frontend: **8 files, 63 tests passed** (upload/remove App test with cache
  update; API client FormData/profile test; `sharpCoverUrl` local path test);
  lint/typecheck clean; build `index-BKyle6xk.js` 279.80 kB (83.46 kB gzip),
  `index-Bsqu8ccd.css` 29.69 kB (6.78 kB gzip), HTML 0.38 kB gzip; `npm audit`
  clean.
