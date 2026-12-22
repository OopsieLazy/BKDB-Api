# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project uses [Semantic Versioning](https://semver.org/) once it ships
versioned releases.

## [Unreleased]

### Added

- Project foundation: contributor guide, coding-style guide, architecture
  notes, roadmap, ADR template and first ADR, PR template, CI workflow, editor
  config, and local-only AI operating rules/skills.
- Industry-standard FastAPI backend layout (`app/`) with SQLAlchemy models,
  Pydantic schemas, CRUD functions, routers, corrected Dewey seed data, pytest
  coverage, and a one-time legacy `bookshelf.db` migration script.
- React 19 + Vite + strict TypeScript frontend in `frontend/`: typed API
  client with FastAPI error parsing, library list/search/author/Dewey filters,
  "Load more" pagination, Add/Edit form with validation, book detail panel,
  confirmed delete, loading/empty/error/retry states, plain design-token CSS,
  and 18 Vitest/Testing Library tests.

### Changed

- Replaced the original single-file API with the `app/` package while keeping
  the original `bookshelf.db` untouched (migrated to the new schema on demand).
- Replaced the default Vite JavaScript counter scaffold with the Bookshelf
  library UI and a dev `/api` proxy to the FastAPI backend (ADR 0002).

### Removed

- Untracked local-only artifacts from git (`__pycache__/`, `.idea/`,
  `bookshelf.db`) and unrelated research PDFs; all remain on disk locally.
