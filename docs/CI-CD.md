# CI/CD pipeline

This project uses GitHub Actions with small, independent jobs so a red check
always points at the right layer. The workflow lives in
[`.github/workflows/ci.yml`](../.github/workflows/ci.yml); dependency update
automation lives in [`.github/dependabot.yml`](../.github/dependabot.yml).

## 1. What runs when

| Trigger | Why |
| --- | --- |
| `pull_request` | Block merges until backend, frontend, and dependency checks pass |
| `push` to `main` | Prove merged `main` still builds/tests; uploads the built frontend artifact |
| `workflow_dispatch` | Manual rerun from the Actions tab |
| Weekly schedule (Monday 05:17 UTC) | Re-run dependency audits even with no code changes, catching newly disclosed CVEs |

Pull-request runs cancel superseded runs on the same branch; pushes and
security runs are not cancelled. Every job has `contents: read` only, and the
workflow uses no repository secrets.

## 2. Jobs and required checks

| Job / check name | Steps | Notes |
| --- | --- | --- |
| **Backend checks** | pip cache → `pip install -r requirements-dev.txt` → `ruff check .` → `ruff format --check .` → Alembic upgrade + `alembic check` on a throwaway SQLite file → `pytest` | The migration step fails if `models.py` and `migrations/` drift; pytest runs Alembic migrations on fresh temp DBs |
| **Frontend checks** | npm cache → `npm ci` → `npm run lint` → `npm run typecheck` → `npm run test` → `npm run build` → upload `frontend-dist-<sha>` artifact (7 days) | Artifact contains the production `frontend/dist` built from the exact commit |
| **Dependency audits** | `pip-audit -r requirements.txt` (runtime Python deps) + `npm ci --ignore-scripts` and `npm audit --omit=dev --audit-level=high` in `frontend/` | Production dependencies are audited; dev tooling updates come through Dependabot |

The frontend job keeps its conditional guard so an early repository state with
no `frontend/` does not fail; today `frontend/package.json` is tracked and the
job runs normally.

## 3. Branch protection (recommended setup)

A green PR review is not enforced by the workflow file itself — configure
GitHub once:

1. Repository **Settings → Branches → Add branch protection rule** for `main`.
2. Enable **Require a pull request before merging**.
   - For a solo maintainer, leave required approving reviews at 0 so you can
     merge your own reviewed PRs; add 1 reviewer if the project gains
     collaborators.
   - Enable **Dismiss stale pull request approvals when new commits are pushed**
     and **Require conversation resolution** when collaborators join.
3. Enable **Require status checks to pass before merging** and select:
   - `Backend checks`
   - `Frontend checks`
   - `Dependency audits`
   (names appear after the workflow first runs on a PR).
4. Enable **Require branches to be up to date before merging** and **Require
   linear history** if using squash merges.
5. Enable **Do not allow bypassing the above settings**, block force pushes,
   restrict deletions of `main`, and enable **Automatically delete head
   branches** after merge.

Check names, branch-protection UI, and repository settings are managed on
GitHub; agents should not silently change protection rules without the owner.
Squash merge is preferred so `main` reads as a list of Conventional Commits.

> **Applied 2026-12-23:** repository ruleset `protect-main` is active on
> `main` with deletion/non-fast-forward/pull-request rules and
> `required_status_checks` (strict) for `Backend checks`, `Frontend checks`,
> and `Dependency audits`.

## 4. Supply-chain and security hygiene

- `permissions: contents: read` at workflow level; no `pull_request_target`,
  no untrusted PR code with write tokens.
- Actions use major-version tags and are kept current by Dependabot's
  `github-actions` updater. If stricter pinning is wanted later, pin full
  commit SHAs and let Dependabot bump them.
- Dependabot opens weekly grouped PRs for `pip`, `npm` (`/frontend`), and
  GitHub Actions; each PR runs the full CI gate before merge.
- `pip-audit` checks `requirements.txt` (runtime only); `npm audit --omit=dev`
  checks production dependencies. Dev-only findings are reviewed with
  Dependabot updates rather than blocking the build on transient test tooling.
- Never place tokens, `.env` files, or database files in workflow logs or
  artifacts. Production auth tokens/database backups are M7 deployment
  concerns and belong in GitHub Environments/deployment host secrets, not in
  CI artifacts.

## 5. Local pre-flight (mirrors CI)

Run the same checks before pushing:

```powershell
# Backend (repo root, venv active)
ruff check .
ruff format --check .
$env:DATABASE_URL = "sqlite:///./migration-check.db"
python -m alembic upgrade head
python -m alembic check
Remove-Item -Force migration-check.db
Remove-Item Env:DATABASE_URL
pytest

# Frontend
cd frontend
npm run lint
npm run typecheck
npm run test
npm run build
npm audit --omit=dev --audit-level=high

# Audit Python runtime dependencies from repo root
cd ..
python -m pip_audit -r requirements.txt
```

The CI database is always a throwaway file; never point CI or tests at a real
library database.

## 6. Artifacts and releases

- Every successful frontend build uploads `frontend-dist-<sha>` for 7 days.
  It is a review/debugging artifact, not yet an automatic deploy.
- **Release workflow (M7, not yet wired):** tag pushes `v*` should run the same
  full gate, build `frontend/dist`, create a source/static bundle with
  `SHA256SUMS.txt`, and publish a GitHub Release. A manual approval /
  environment gate should guard publishing.
- **Deployment (M7+, once the always-on station PC LAN host and auth ADR are ready):**
  prefer pull-based deployment (a self-hosted runner or Task Scheduler/systemd
  job on the workstation pulls a verified release artifact, runs backups, runs
  Alembic migrations, restarts the service, and checks `/health`). Keep
  deployment credentials only on the host/GitHub Environment, never in the
  repo; include a rollback step (previous artifact + SQLite backup).

## 7. Hardening roadmap (prioritized)

1. **Now:** enable `main` branch protection with the three required checks;
   review Dependabot PRs weekly.
2. **Before M6/M7:** add browser-level smoke tests (Playwright CDP against the
   built UI + FastAPI temp DB) and an accessibility scan (axe) as a CI job.
3. **Before release:** add the tag-triggered release workflow, checksums, and
   SPA-fallback static hosting smoke test (includes refreshing `/books/1`).
4. **Optional later:** coverage thresholds, SBOM/dependency-review action,
   signed artifacts, staging environment, and self-hosted deploy runner.
