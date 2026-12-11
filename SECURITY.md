# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | Yes — security fixes accepted |
| < 0.1 | No |

## Reporting a vulnerability

**Do not open a public GitHub issue for a security vulnerability.**

Report it privately to the repository owner
(`jawadahmadtemore` on GitHub — use a private message / security advisory).
Include:

- a description of the issue and its impact,
- steps to reproduce (without attacking a live deployment),
- the version/commit affected, if known.

You will get an acknowledgement, and a fix will be prepared before any
public disclosure. Please allow reasonable time for a fix before disclosing.

## Security practices in this project

- Secrets live only in `.env` (never committed; see `.gitignore` and
  `.env.example` — placeholders only).
- JWTs sign API access; YouTube OAuth tokens are encrypted at rest with
  `ENCRYPTION_KEY` (Fernet).
- Role-based access control: only project owners/admins can approve,
  upload or publish; see `docs/SECURITY.md` and `tests/test_security.py`.
- Uploaded files are type- and size-checked (`MAX_UPLOAD_MB`); user uploads
  are stored outside the web root / in object storage.
- Rate limiting is enabled by default (`RATE_LIMIT_PER_MINUTE`).
- Dependencies are scanned in CI where configured; keep them up to date.

## If you think a secret leaked

Rotate it immediately (API keys, `JWT_SECRET`, `ENCRYPTION_KEY`,
Google OAuth client secret), then report it as above. Rotating
`ENCRYPTION_KEY` invalidates previously stored YouTube tokens — users
will need to reconnect YouTube.
