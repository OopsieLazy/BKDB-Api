# Contributing to Bookshelf

This project is **AI-assisted, not vibe-coded**. Every change should be
planned, understandable, tested, reviewed, and documented so a human maintainer
can continue without chat history.

## 1. Ways of working

1. **Read first.** Check [`docs/ROADMAP.md`](docs/ROADMAP.md),
   [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), and relevant ADRs before
   changing code.
2. **Agree on scope.** For non-trivial work, write a short plan: goal,
   acceptance criteria, files/areas touched, verification, and out-of-scope
   items. Ask when requirements are ambiguous or costly to reverse.
3. **Small increments.** Keep each branch/PR to one logical change and leave
   the repo working at every commit.
4. **Verify, don't assume.** Run the checks and report what actually ran.
5. **Review from a fresh angle.** Before finishing, review the diff for
   correctness, security, performance, maintainability, accessibility (UI), and
   missing docs. Record a short note in `docs/reviews/`.
6. **Update docs.** Roadmap status, ADRs, architecture, changelog, and setup
   docs are part of "done".
7. **Push back.** If a shortcut skips tests, breaks the roadmap, or hides a
   risk, say so, explain the consequence, and propose a safer option.

## 2. Coding standards

- **Python:** follow [`docs/STYLE.md`](docs/STYLE.md). Type hints on public
  functions, `snake_case`, small modules, docstrings/plain-language comments
  explaining *why*, no dead code or commented-out blocks.
- **SQL:** SQLAlchemy models are the schema source of truth; queries are
  parameterized (ORM or bound parameters). Schema changes are forward-only
  Alembic migrations under `migrations/versions/` (current head:
  `0005_reading_statuses`); never edit a released migration; startup upgrades
  fresh and pre-Alembic M1 databases.
- **API:** routers handle HTTP only; `crud.py` has no HTTP knowledge; Pydantic
  schemas validate input and shape output; proper status codes (200/201/204/
  400/404/422); never write data over GET.
- **Security/privacy by default:** local-first, no telemetry or required
  accounts, validate at boundaries, secrets never enter git, database files and
  `.env` are ignored, external URLs are constructed from known providers only.
- **Frontend (`frontend/`):** React 19 + Vite + strict TypeScript, design-token
  CSS, components use an `api` module (never raw `fetch` in components),
  accessible keyboard/focus/contrast, Vitest + Testing Library tests.
- **Dependencies:** prefer platform features and small libraries; justify a new
  runtime dependency in the PR and ADR when costly to reverse.
- **Comments/documentation:** write in plain, beginner-friendly English with
  short paragraphs. Preserve the project's direct voice (see `docs/STYLE.md`).

## 3. Git and pull-request workflow

- Default branch: `main`. Work on short-lived branches:
  `feat/<slug>`, `fix/<slug>`, `docs/<slug>`, `chore/<slug>`, `refactor/<slug>`,
  `test/<slug>`, `ci/<slug>`.
- Use **Conventional Commits**: `type(scope): summary`, where type is one of
  `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `ci`, `build`, `perf`.
  The body explains *why* when non-obvious.
- One logical change per commit. Do not mix refactoring with behavior changes
  unless unavoidable.
- Open a PR using `.github/pull_request_template.md`; fill in verification
  evidence and review notes. Required CI checks (backend; frontend once added)
  must pass before merge. Prefer **squash merge** so `main` stays readable.
- Keep your branch current with `git fetch origin && git rebase origin/main`
  (or merge `main` if the branch is shared). After merge, delete the branch and
  update local `main` with `git pull --ff-only`.
- **Never** force-push, rewrite pushed history, or delete branches without
  explicit owner approval. Never commit secrets, `.env`, databases, build
  output, or editor junk.
- Push/open/merge PRs only for verified work.

### Commit examples

```text
feat(api): add ISBN lookup endpoint with Open Library fallback
fix(api): reject unknown Dewey divisions with 422
test(api): cover legacy database migration and FK enforcement
docs: record v0.1 architecture decision
chore: untrack generated database and cache files
```

## 4. Verification gates

Backend (required for every backend change):

```powershell
ruff check .
ruff format --check .
pytest
```

Frontend (once `frontend/` is tracked; also run from `frontend/`):

```powershell
npm run lint
npm run typecheck
npm run test
npm run build
```

If a check cannot run, say so explicitly and record why in the PR/handoff.
Never report a check as passing when it was not run.

## 5. Documentation map

| Doc | Purpose | Tracked? |
| --- | --- | --- |
| `README.md` | What it is, quick start, doc links | Yes |
| `CONTRIBUTING.md` | This guide | Yes |
| `docs/STYLE.md` | Style, naming, comment voice | Yes |
| `docs/ARCHITECTURE.md` | Components, data flow, invariants | Yes |
| `docs/ROADMAP.md` | Owner-approved milestones | Yes |
| `docs/DEVELOPMENT.md` | Setup, commands, env vars, troubleshooting | Yes |
| `docs/CI-CD.md` | GitHub Actions jobs, branch protection, audits, release/deploy roadmap | Yes |
| `docs/decisions/NNNN-*.md` | ADRs for costly-to-reverse decisions | Yes |
| `docs/reviews/YYYY-MM-DD-*.md` | Dated senior review notes | Yes |
| `CHANGELOG.md` | User-visible changes | Yes |
| Local AI rules/skills/handoff | Personal workflow tooling | Ignored locally |

Meaningful choices get an ADR (one decision per file, supersede never delete).
Every work chunk ends with updated roadmap/handoff and a review note.

## 6. Human maintenance checklist

- **Every PR:** small diff, clear title/body, tests, docs, review note, green CI.
- **Weekly/monthly:** review dependency updates and audit output, prune the
  roadmap, archive stale branches, back up your `bookshelf.db` (it is ignored
  by git), and check the app starts from a clean checkout.
- **Before changing schema:** write/adjust an ADR, add a forward-only migration
  with upgrade test, and keep legacy import paths documented.
- **After a release/tag:** update `CHANGELOG.md`, verify install/setup from the
  README in a clean environment, and link the release notes.
- **When a procedure repeats:** capture it as a local skill or checklist in
  tracked docs if it benefits all contributors.
