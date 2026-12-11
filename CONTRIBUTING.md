# Contributing to YouTube AI Autopilot

Thanks for helping. Keep contributions small, tested, and honest about limits.

## How to contribute

1. Fork the repository and create a branch from `main`:
   `git checkout -b feat/short-description` (or `fix/...`, `docs/...`).
2. Set up locally (see README.md): `cp .env.example .env`, install the
   backend and frontend dependencies, run `alembic upgrade head`.
3. Make your change. Follow the existing style:
   - Python: `ruff` + `black` (see `.github/workflows/lint.yml`).
   - TypeScript/React: ESLint + Prettier conventions in `frontend/`.
4. Add or update tests in `tests/` (backend) or `frontend/tests/`.
   Run `pytest` and `cd frontend && npm test` — both must pass.
5. Update docs if behaviour, endpoints or env vars change.
6. Open a pull request using the PR template. Describe what changed, how
   you tested it, and any follow-ups you did not do.

## Rules

- **No secrets.** Never commit API keys, tokens, `.env` files, or real
  credentials. Use placeholders only.
- **No auto-publish.** Any change touching the approval/upload flow must
  keep the rule: nothing goes public on YouTube without explicit publish
  approval. Add a test proving it (`tests/test_approval_workflow.py`).
- **No fabricated output.** If a provider is not configured, return the
  `provider_not_configured` error — never fake generated content.
- **Migrations:** schema changes need an Alembic migration
  (`alembic revision --autogenerate -m "..."`).
- **Keep it free-tier friendly:** prefer free/open-source libraries and
  avoid adding a paid service as a hard dependency.

## Reporting bugs

Use the bug-report issue template (`.github/ISSUE_TEMPLATE/bug_report.md`).
Include steps to reproduce, expected vs actual behaviour, and logs
(redact any keys/tokens).

## Code of conduct

Be respectful and constructive — see [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
