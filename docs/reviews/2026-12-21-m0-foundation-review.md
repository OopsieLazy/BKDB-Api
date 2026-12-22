# Senior-developer review — M0 foundation

- **Date:** 2026-12-21
- **Scope:** separate worktree bootstrap, git hygiene, tracked project docs,
  roadmap/ADRs, PR template, CI workflow, local-only AI operating rules and
  skills, untracking local artifacts and unrelated research PDFs.
- **Verdict:** **Approved.** Foundation is clean, documented, and ready for M1.

## Findings / resolutions

| Area | Finding/risk | Resolution |
| --- | --- | --- |
| Working copy safety | Editing in the original folder could mix AI changes with the owner's current state, and untracked `frontend/`/HTML would be missing from a worktree. | Created `..\BKDB-Api-ai` as a git worktree on `chore/m0-foundation`; copied untracked `frontend/` and `Bookshelf API explained.html`; original folder untouched. |
| Tracked junk | `.idea/`, `__pycache__/`, `bookshelf.db`, and unrelated finance PDFs were tracked; no root `.gitignore`/`.editorconfig`/`.gitattributes`. | Untracked them with `git rm --cached` (files kept on disk), added ignore rules, LF/editor config; `Research Papers/` and HTML explainer ignored. |
| Docs split | Personal AI rules and workflow notes can clutter the public repo, while shared standards must be visible to humans/agents. | Tracked `README`, `CONTRIBUTING`, `CHANGELOG`, `LICENSE` (MIT), `docs/STYLE`, `ARCHITECTURE`, `ROADMAP`, `DEVELOPMENT`, ADRs, reviews, PR template, CI. Git-ignored `deepseek.md`, `AGENTS.md`, `opencode.jsonc`, `.opencode/`, `docs/HANDOFF.md`, `docs/skills.md`. |
| Always-on AI rules | Instructions only help if loaded before every prompt. | Added `opencode.jsonc` with `instructions: ["deepseek.md", "CONTRIBUTING.md"]` plus `AGENTS.md` entry point; verified OpenCode loaded both in the session. `gh` CLI is absent on this machine; pushes will use git credentials and PR page may need manual creation if no API token. |
| Static/personal data | `.env`, DB files, build output and local tooling could be committed later. | `.gitignore` covers Python/Node caches, venvs, `.env`, `*.db`, frontend `dist/`, IDE/OS files, local AI files, references/research. |
| CI workflow | A CI file with frontend commands would fail before `frontend/` is tracked. | CI has a backend job (ruff + format + pytest) and a conditional frontend job that skips until `frontend/package.json` is tracked; workflow syntax is simple GitHub Actions. |
| Frontend scaffold | `frontend/` is still the default Vite counter app and not part of M0/M1. | Kept locally and temporarily excluded via shared `.git/info/exclude` so status stays clean; remove that exclude when M2 tracks the real frontend. |

## Verification evidence

- Worktree: `git worktree list` shows the new worktree on `chore/m0-foundation`
  based on `affb678`; original working copy still has its own untracked
  `frontend/` and HTML explainer.
- `git check-ignore -v` confirms all local AI/workflow/reference/artifact paths
  are ignored; `frontend/` temporarily excluded locally only.
- Local OpenCode session loaded `AGENTS.md`, `deepseek.md`, and
  `CONTRIBUTING.md` automatically as shown by the injected instructions.
- M1 backend checks also included in this PR pass: `ruff check .` (clean),
  `ruff format --check .` (31 files formatted), `pytest` (21 passed).

## Remaining limits / follow-ups

- `gh` (GitHub CLI) is not installed; branch push uses git credentials. If no
  token is available, open the PR manually via the GitHub compare URL.
- `frontend/` scaffold remains untracked until M2 migration to strict TypeScript.
- No branch-protection settings applied yet; configure `main` protection
  (require PR + CI) in GitHub repository settings when convenient.
- No Alembic yet; introduce it before the first schema-changing feature
  (M2.5/M3), per ADR 0001.
