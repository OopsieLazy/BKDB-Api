# ADR 0017 — Full-instance backup archive and offline restore

- **Status:** Accepted
- **Date:** 2026-12-25
- **Deciders:** Owner, Agent
- **Related:** ADR 0001 architecture, ADR 0016 local covers, M5 data
  completeness, M7 backup runbook/LAN hosting

## Context

M5.3 added local cover files outside SQLite (`COVERS_DIR`), so backups must
cover both the database and covers consistently. Before M6/M7 (LAN hosting on
a always-on station PC), the owner needs a way to snapshot all profiles/
reading data/private notes/books/tags/locations/covers and restore it safely.
Exposing an HTTP restore that replaces the live SQLite database under active
requests would be risky; restoring should be an explicit offline operation.

## Decision

- **Backup API:** `GET /api/backup` returns a ZIP (`application/zip`,
  attachment `bookshelf-backup-YYYYMMDD-HHMMSS.zip`) created by
  `app/backup.py:create_backup_bytes()`:
  - `bookshelf.db` — consistent snapshot made with `sqlite3` online backup
    API into a temporary file (never a raw copy of a live DB);
  - `manifest.json` — `format: "bookshelf-backup/1"`, UTC `created_at`,
    `alembic_revision`, table counts (`books`, `authors`, `profiles`,
    `shelves`, `reading_entries`, `tags`), referenced cover filenames;
  - `covers/<filename>` — only validated local cover files referenced by a
    book's `/api/covers/...` URL (orphan/unreferenced files excluded).
  Backup content includes all profiles/private notes, so docs warn to keep it
  private; endpoint is loopback-only like the rest of the unauthenticated
  local app until M7 auth/hosting.
  - Missing DB returns 404; filesystem/config failure returns 500 without
    exposing paths.
- **Offline restore CLI:** `scripts/restore_backup.py archive.zip
  --database bookshelf.db --covers-dir data/covers [--force]`:
  - validates ZIP structure: only `manifest.json`, `bookshelf.db`, and
    `covers/<generated filename>` allowed (no duplicates, nested/traversal
    paths, or other files); manifest format checked; caps manifest 1 MB,
    DB 200 MB, each cover 2 MB;
  - validates SQLite snapshot (`PRAGMA integrity_check`, required tables
    `books`/`reading_entries`/`alembic_version`) before touching target paths;
  - refuses existing database or non-empty covers directory without `--force`;
  - with `--force`, copies existing DB to
    `<name>.pre-restore-<timestamp>.bak` and covers dir to
    `<name>.pre-restore-<timestamp>` before replacing; staged temp files are
    swapped into place; prints JSON `RestoreReport` (counts/revision/safety
    paths).
- **Frontend:** `/profiles` page adds native **Download backup (ZIP)** link
  (`href="/api/backup" download`) with privacy/stop-server note; no client
  fetch, no new dependency/schema migration.
- **Deployment/runbook:** regenerate backups before upgrades; copy archive
  off-machine; stop uvicorn before restore; `data/covers` is ignored by git
  and included in backup archives.

## Options considered

| Option | Pros | Cons | Why not chosen |
| --- | --- | --- | --- |
| ZIP with SQLite online snapshot + manifest + referenced covers, offline restore CLI (chosen) | Consistent DB, covers included, safe offline restore with pre-restore copies; testable; no dependency | Manual restore step while server stopped; zip in memory (home-library size) | Chosen |
| Raw copy of `bookshelf.db` + folder | Trivial | Not consistent under WAL/writes, no validation/manifest, easy to mix versions | Rejected |
| HTTP restore endpoint | One-click restore from UI | Replaces DB under live requests, auth absent, high blast radius | Unsafe before auth/ops |
| Export JSON only | Portable | Loses SQLite schema/migration state/indexes/foreign keys; large reimport logic | Not a complete backup |

## Consequences

- **Positive:** one downloadable archive captures all profile/reading/catalog
  data and actual local cover bytes; restore is deterministic, validated,
  path-safe, and refuses accidental overwrite; pre-restore safety copies;
  no schema/dependency change.
- **Negative / trade-offs:** backup bytes built in memory; no automatic
  scheduled backups/encryption; remote provider cover URLs are not downloaded
  (only metadata URLs remain; local uploaded covers included); restore is CLI
  only (documented stop-server workflow) until M6/M7 polish/hosting.
- **Follow-ups:** scheduled/rotating backups and off-machine copy (M7 runbook),
  optional encryption, backup UI polish in M6, orphan cover cleanup, Goodreads
  CSV export and optional Dewey sections/multiple copies remain M5.

## Verification

- Backend: **87 tests passed** (+3: archive manifest/snapshot/cover check,
  restore round-trip + refusal + forced safety copies, unsafe/invalid archive
  rejection); ruff check/format clean (103 files); `pip_audit` clean; Alembic
  check unchanged at `0007_tags`. CLI `main()` smoke as a subprocess in a temp
  dir: restore exit 0, existing-target refusal exit 1, `--force` exit 0 with
  pre-restore DB copy; this caught missing `reading_entries` in
  `REQUIRED_TABLES`, now included.
- Frontend: **8 files, 63 tests passed** (Profiles page backup link assertion);
  lint/typecheck/build/audit clean; build `index-CHqZhXE6.js` 280.12 kB
  (83.57 kB gzip), `index-BodwsYLE.css` 29.82 kB (6.80 kB gzip).
