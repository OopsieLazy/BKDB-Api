# Coding style and project voice

This guide keeps the codebase readable for the owner, future human maintainers,
and AI contributors. It preserves the plain, practical voice of the original
`main.py` while adopting industry-standard structure.

## 1. The voice

- **Direct and plain.** Say what the code does and why in everyday English.
  Prefer short sentences over clever abstractions or jargon.
- **Beginner-friendly "why" comments.** Explain decisions a new reader would
  otherwise have to reverse-engineer (for example why foreign keys are switched
  on per connection, or why an ISBN is normalized before storage). Do not
  narrate every line.
- **Short paragraph blocks.** Group related statements with blank lines; use
  concise section banners for larger groups (for example `# --- Books ---` or
  `# 200s` above seed rows).
- **Pragmatic, not cute.** Keep the owner's direct tone; avoid corporate
  filler, marketing language, emoji, and jokes inside technical docs.
- **Explain the "why", not just the "what".** A comment like
  `# SQLite ignores foreign keys unless every connection turns them on.` is
  better than `# enable foreign keys`.

## 2. Python

- Python 3.11+ syntax; 4-space indentation; UTF-8; LF line endings.
- `snake_case` for modules, functions, variables, and DB tables/columns.
- `PascalCase` for classes (SQLAlchemy models, Pydantic schemas, exceptions).
- `UPPER_SNAKE_CASE` for constants (seed lists, limits).
- Type hints on public functions and route handlers; use modern unions
  (`str | None`).
- Small modules with one job:
  - `routers/` — HTTP only (status codes, dependencies, HTTP errors).
  - `crud.py` — database operations only; never imports `HTTPException`.
  - `schemas.py` — request/response shapes and field validation.
  - `models.py` — database tables and relationships.
- Docstrings for modules, public functions, and non-obvious helpers. They
  should tell a beginner what the function is for and any important rule.
- No dead code, no commented-out snippets, no TODO without an owner/roadmap
  reference. Old code stays recoverable in git history.
- Use parameterized SQL or SQLAlchemy expressions; never interpolate user text
  into SQL strings.

### Naming

- Name functions after the action and the domain object: `create_book`,
  `get_or_create_author`, `list_dewey_classes`.
- Avoid vague duplicates like the original file's many `root` handlers.
- Use `dewey`, not `dewie`, in new code, files, API paths, and docs. Legacy
  spellings only appear inside the one-time migration script where old tables
  are read.

## 3. Database style

- SQLAlchemy 2.x declarative models with `Mapped[...]` / `mapped_column`.
- Plural snake_case table names: `books`, `authors`, `ddc_classes`,
  `ddc_divisions`, `ddc_sections`, `book_images`, and later reading tables.
- Foreign keys are declared in models and enforced on every SQLite connection
  with `PRAGMA foreign_keys = ON`.
- `created_at` / `updated_at` are database-managed; updates bump `updated_at`.
- Seed data lives in `app/seed.py`, grouped and commented by DDC hundreds, and
  is idempotent (safe to call at every startup).
- Schema changes are forward-only migrations once Alembic is introduced; never
  edit a released migration. The old single-file database is imported by
  `scripts/migrate_legacy_db.py`, leaving the original file untouched.

## 4. API style

- REST URLs name things, HTTP methods name actions:
  - `GET /api/books` list/search (query params: `search`, `author_id`,
    `division_id`, `skip`, `limit`)
  - `POST /api/books` → `201 Created`
  - `GET /api/books/{id}` → `200` or `404`
  - `PATCH /api/books/{id}` partial update
  - `DELETE /api/books/{id}` → `204 No Content` or `404`
- Separate schemas for input, update, and output (`BookCreate`, `BookUpdate`,
  `BookRead`). Optional fields are nullable; partial updates use
  `exclude_unset=True`.
- Return nested, keyed JSON (`author`, `division`), never raw row tuples.
- Validation errors are `422` naming the field; business-rule checks (for
  example a division that does not exist) return clear `422`/`404` details.
- CORS is configured from `CORS_ORIGINS`; Vite proxies `/api` in development.

## 5. Frontend (`frontend/`)

- React 19 + Vite + strict TypeScript, function components, local state where
  possible.
- `PascalCase` for components and types, `camelCase` for functions/variables.
- Components never call `fetch` directly; all backend calls live in an `api`
  module with shared error normalization.
- Plain CSS with custom properties (design tokens); clear focus styles, AA
  contrast, keyboard operation, reduced-motion support.
- **Visual direction (M4.5+, ADR 0010/0011):** editorial reading room — parchment
  paper, forest green, antique gold rules, serif display type, flat surfaces
  and **square edges everywhere** (no border-radius). The catalogue stays a
  flat numbered list with large (6×9rem desktop) print-shadow covers and
  tracked metadata; the kiosk wheel is a dark forest spotlight stage with large
  cream poster cards and a gold-rimmed center. Include a skip link and
  `aria-current` for the active header destination; keep header static on
  phones.
- **Corners:** square edges everywhere — no border-radius on buttons, inputs,
  panels, covers, badges or wheels (ADR 0011). Keep shadows flat and crisp;
  do not reintroduce rounded corners without owner approval.
- **List layout:** prefer flat rows inside one bordered list over a bubble
  (border/shadow/radius) per item; show large, sharp cover thumbnails for
  books (upgrade provider size/zoom via `sharpCoverUrl`); avoid decorative
  noise. Keep the **True list** mode as an additional text-only dense view:
  slim square-edged boxes with only title/author text and the compact status
  select, no covers or placeholders (ADR 0013).
- **Shelf labels:** keep strict DDC numbers separate from local collection and
  shelf call codes (e.g. `813.6` vs `YA Fiction · YA SHU`); display both
  plainly, never as competing classification systems. Home location is
  optional shared book metadata (`Home room`, `Home shelf`, `Home box`) shown
  as a compact `room · shelf · box` summary; don't confuse it with per-profile
  reading shelves.
- **Library tags:** shared catalogue tags (e.g. `signed`, `favorites`) are
  separate from per-profile reading shelves; show them as plain text lists/
  filters, reuse spelling case-insensitively, and keep tag input comma-
  separated with clear validation (max 40 chars, 30 tags).
- **Reading data:** keep canonical book metadata separate from per-profile
  reading state (status, rating, review, dates, shelves); statuses are
  MAL-like (`Want to read`, `Currently reading`, `Completed`, `On hold`,
  `Dropped`), form controls stay labelled, nullable fields clear explicitly,
  and Goodreads import previews and reports row errors/warnings instead of
  silently guessing. The main dashboard keeps a compact **List** status
  dropdown and per-row **Status** select that save per active profile; show
  save failures inline.
- **Kiosk wheel:** keep the center selected and neighbors visible with depth;
  drag/arrows rotate, side covers spin to center, center/Enter/Open opens the
  book; covers sit poster-wide (4/5) on a dark forest spotlight stage with
  cream cards and a gold-rimmed center, no WebGL dependency, reduced-motion
  snaps instantly, list view remains the dense/accessible alternative.
- **Backups:** full backup archives contain all profiles/reading notes and
  local covers; keep downloads private, store off-machine, and stop the server
  before offline restore (`scripts/restore_backup.py`). Restore refuses
  overwrite without `--force`, which preserves pre-restore copies.
- **Covers:** prefer local uploaded covers (sharp, offline) when present; keep
  provider cover URLs working and fallback to division code when image fails.
  Upload controls show busy/error states and never delete remote provider
  files.
- **Edition prefill:** title/author search returns candidate editions; show
  them as flat rows with cover, year, publisher, ISBN, and provider, and only
  prefill the form when the owner chooses one. Never save automatically from a
  lookup/search result; ISBN lookup stays available.
- **Local profiles:** make the active profile visible in the header and keep
  the switcher labelled; show `Active`/`Default` as text (not color-only); use
  a two-step confirmation for profile deletion and never expose delete for the
  default profile. Profiles are local names with no passwords, so copy must not
  imply account security; keep the catalogue shared and reading state scoped
  to the active profile. See ADR 0009 and the M4.5 editorial visual system in
  ADR 0010.
- **Routed pages:** library list is `/`; add/detail/edit are separate URL
  pages (`/books/new`, `/books/:id`, `/books/:id/edit`) built with `AppLink`
  and the small History router; keep list view as the home page.
- Small colocated Vitest + Testing Library tests for behavior and failure
  paths.

## 6. Comments, docs, and commits

- Markdown docs use short paragraphs, headings, tables for quick scanning, and
  concrete commands that actually work on Windows and Linux.
- Conventional Commits (`type(scope): summary`) in the imperative mood; explain
  *why* in the body. The summary stays short; the body keeps the human voice.
- Never claim a check passed without running it. Record evidence in the PR,
  review note, or handoff.
