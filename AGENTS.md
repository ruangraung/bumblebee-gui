# AGENTS.md

Instructions for coding agents working in this repository, including Pi, OpenCode, and Hermes. This file is public guidance: never put credentials, private hostnames, local credential paths, or personal details in it.

## Security gate (before every commit and push)

Code repositories only. Run these in order, and never skip them for speed:

1. Ensure `gitleaks` is installed (`brew install gitleaks`) and the pre-commit hook is active (see the repo's hook installer or `.githooks/`). The hook fails closed when the scanner is missing.
2. Audit `.gitignore` so `.env` files, secrets, local configs, and generated runtime data can never be staged.
3. Run a full-codebase scan, `gitleaks detect --source . --no-banner`, and confirm zero findings. A staged-only hook pass is not a substitute for the full scan before a push.
4. Only after both checks are clean, commit and push. Do not use `git commit --no-verify` to bypass the gate.

Credentials belong in environment variables or a secret manager, never in source, fixtures, tests, examples, or docs. Markdown-only notes vaults are exempt from the gitleaks scan, but keep their `.gitignore` discipline.

## Writing and code quality

Antislop is mandatory on every coding session. Apply it to code, comments, docs, commit messages, and pull request text. No em dashes in authored text, no buzzwords or fabricated claims, no invented statistics, one line of reason for each non-obvious decision, and verify the artifact by running or inspecting it before calling it done.

Markdown prose flows: one paragraph is one continuous line with blank lines between paragraphs. Lists, tables, frontmatter, and code fences are exempt. Commit messages keep the conventional 72-column wrap, describe the current state rather than the edit, and carry no internal QA checklists or chat voice.

## Operating discipline

Dry-run any script in the actual execution environment and show its output before shipping it to a scheduled job or delivery path. Ask before cloning, mirroring, downloading, unpacking, or vendoring any third-party repository, archive, or binary onto the host. Read-only API reads and checking out repositories already owned for the task do not need approval.

Before inventing a workflow for this machine, check local operator notes and repository docs for hard operational facts. Append dated sections to structured docs rather than rewriting their history, and never copy private notes into this repository.

Provider and model selection is operator-local. Keep provider endpoints, key paths, and account-specific model IDs in user-level harness config, never in this repository.

## Repository specifics

Python backend under `backend/`, npm frontend at the repository root, Docker Compose for local stacks. Follow `CONTRIBUTING.md` for review gates and commit prefixes.

- Backend tests: `python -m pytest backend/tests -q` (dev dependencies in `backend/requirements-dev.txt`).
- Frontend: `npm ci`, `npm run test`, `npm run typecheck:config`, `npm run build`.
- Supply-chain gate: Socket via `python scripts/socket_gate.py` as wired in `.github/workflows/ci.yml`, plus `npm audit` and `pip-audit`.
- Hook: `.git/hooks/pre-commit` runs gitleaks on staged changes. Full scan: `gitleaks detect --source . --no-banner`.
- CI runs five gates (Socket, gitleaks, dependency audits plus tests, build, CodeScene). Keep changes to one concern per pull request.
- Never commit secrets, real home paths, hostnames, or operator fingerprints in fixtures, screenshots, commit messages, or pull request text. Use placeholder paths like `/home/you/projects`.
- When running inside a sandboxed workspace, its local safety rules also apply (write scope, blocked paths, project-scoped Docker only).
