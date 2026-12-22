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

### Changed

- Replaced the original single-file API with the `app/` package while keeping
  the original `bookshelf.db` untouched (migrated to the new schema on demand).

### Removed

- Untracked local-only artifacts from git (`__pycache__/`, `.idea/`,
  `bookshelf.db`) and unrelated research PDFs; all remain on disk locally.
