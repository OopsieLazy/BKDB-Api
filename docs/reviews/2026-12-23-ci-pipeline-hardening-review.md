# Senior-developer review — CI/CD pipeline hardening

- **Date:** 2026-12-23
- **Scope:** `.github/workflows/ci.yml`, `.github/dependabot.yml`,
  `requirements-dev.txt`, `docs/CI-CD.md`, CONTRIBUTING doc map.
- **Verdict:** **Approved.** Pipeline adds migration drift checking, dependency
  audits, caches, artifact retention, manual/scheduled runs, and Dependabot
  without bloating the build or trusting PR code with write tokens.

## Findings / resolutions

| Area | Finding/risk | Resolution |
| --- | --- | --- |
| Schema drift | CI ran pytest (which migrates temp DBs) but never proved `models.py` and Alembic revisions agreed, so a model edit without a migration could merge. | Backend job now runs `python -m alembic upgrade head` + `python -m alembic check` against a throwaway SQLite file, then removes it. Verified locally: "No new upgrade operations detected." |
| Dependency CVEs | No automated audit of runtime Python or production npm dependencies; new CVEs on unchanged code would go unnoticed. | New `Dependency audits` check (`pip-audit -r requirements.txt` + `npm audit --omit=dev --audit-level=high` after lockfile install). Added `pip-audit` to `requirements-dev.txt` for local parity. Weekly schedule reruns audits. Both audits clean locally today. |
| Supply-chain updates | Manual dependency checking drifts and misses transitive updates. | Added `.github/dependabot.yml` for pip, frontend npm, and GitHub Actions weekly grouped PRs with conventional `chore` prefixes; CI runs on each PR. |
| Speed & feedback | No pip caching; no artifact from successful frontend build to inspect/deploy later. | `actions/setup-python` pip cache keyed on requirements; Node cache already keyed on frontend lockfile; successful frontend job uploads `frontend-dist-<sha>` for 7 days (`if-no-files-found: error`). |
| Triggers/concurrency | Only push/PR; no manual rerun; all runs cancelled on new push. | Added `workflow_dispatch` and weekly schedule; PR runs still cancel superseded ones while pushes/security runs are preserved. Job names remain stable (`Backend checks`, `Frontend checks`, `Dependency audits`) for branch protection. |
| Security posture | Workflows could accidentally receive write tokens or be triggered insecurely. | `permissions: contents: read` retained; no `pull_request_target`, no repository secrets, fixed trusted actions, audit job never runs untrusted code with write access. |
| Documentation/process | Pipeline rules, required checks, releases, and self-host deploy path were undocumented. | Added `docs/CI-CD.md` (triggers, jobs, branch-protection steps, local pre-flight, artifacts, release/deploy roadmap, future browser/axe/coverage work) and linked from CONTRIBUTING. |
| YAML validity | Workflow syntax errors waste a push. | Parsed both YAML files with PyYAML; jobs/steps/updaters confirmed. `pip-audit` and npm audit rerun after requirements change. |

## Verification evidence

- `.github/workflows/ci.yml` parses: jobs `backend` (7 steps), `frontend` (9),
  `security` (7); triggers include PR, main push, `workflow_dispatch`, weekly
  schedule.
- `.github/dependabot.yml` parses: pip `/`, npm `/frontend`, github-actions `/`.
- `pip-audit -r requirements.txt` -> No known vulnerabilities found.
- `npm audit --omit=dev --audit-level=high` in `frontend/` -> 0 vulnerabilities.
- Local Alembic drift smoke on throwaway DB (M2.6 handoff): upgrade head +
  check -> "No new upgrade operations detected." (exit 0).

## Remaining limits / owner actions

- **Branch protection is not set by the workflow file.** Owner should apply
  the recommended GitHub branch-protection settings (details in
  `docs/CI-CD.md` §3) so `Backend checks`, `Frontend checks`, and
  `Dependency audits` are required before merging `main`.
- New workflow has not yet run on GitHub until pushed; verify first CI run on
  this PR (including `alembic` entry point via `python -m alembic`).
- No release workflow or deployment automation yet: no production host/auth
  exists; planned for M5 with tag artifacts, checksums, environment approval,
  self-hosted pull deploy, health check, and backup/rollback.
- No browser-level E2E/axe/coverage gates yet; prioritized as future hardening.
