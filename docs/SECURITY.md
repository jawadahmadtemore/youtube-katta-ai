# Security

## Threat model (v0.1.0)

The platform stores YouTube OAuth tokens, AI provider keys and user
content. The main risks are credential leakage, unauthorised publish,
and malicious uploads. See also the repo-level [SECURITY.md](../SECURITY.md)
for vulnerability reporting.

## Controls

- **Secrets:** only in `.env`, never committed (`.gitignore`, `.env.example`
  holds placeholders only). Rotate immediately if leaked.
- **Auth:** JWT (HS256, `JWT_SECRET`); short expiry (`JWT_EXPIRE_MINUTES`,
  default 1440). Passwords hashed, never stored in plain text.
- **Authorisation (RBAC):** roles `owner` / `admin` / `member`. Only
  owner/admin can approve stages, upload, or publish. Every approval is
  written to `stage_approvals` and `audit_logs`.
- **Publish gate:** upload approval and publish approval are separate;
  a video cannot become public without explicit publish approval, even
  if it was already uploaded. Enforced server-side, not just in the UI.
- **OAuth tokens:** YouTube tokens encrypted at rest with `ENCRYPTION_KEY`
  (Fernet). Rotating that key invalidates stored tokens — users reconnect.
- **Uploads:** file type allow-list, size cap (`MAX_UPLOAD_MB`), stored
  outside the web root / in object storage; never executed.
- **Rate limiting:** `RATE_LIMIT_PER_MINUTE` (default 60) on the API.
- **CORS:** allow-list only the frontend origin (`CORS_ORIGINS`).
- **TLS:** terminate at nginx in production; never expose Postgres/Redis
  publicly (see `docker-compose.prod.yml`).

## What is NOT covered in v0.1.0

- No 2FA / SSO; no per-user API keys for the platform API itself.
- No content moderation of generated scripts beyond the provider's own
  filters — the human approval step is the control.
- Audit logs are append-only by convention, not cryptographically sealed.

## Reporting

Do not open a public issue for a vulnerability — report privately to the
repository owner (`jawadahmadtemore` on GitHub). See [SECURITY.md](../SECURITY.md).
