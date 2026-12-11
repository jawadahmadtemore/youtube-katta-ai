# Infrastructure

Supporting files for deploying YouTube AI Autopilot. The Dockerfiles live
with the code (`backend/Dockerfile`, `frontend/Dockerfile`); this folder
holds everything around them.

## Contents

| File | Purpose |
|---|---|
| `nginx.conf` | Reverse-proxy example: `/` → frontend (`:3000`), `/api/` + `/health` → API (`:8000`). Replace `example.com`, add TLS (certbot) before production use. |
| `backup.sh` | PostgreSQL backup via `pg_dump` (Docker or local). Writes `backups/youtube_autopilot-YYYYMMDD-HHMMSS.sql.gz`, keeps the last 14. Run nightly from cron: `0 2 * * * /path/to/repo/infra/backup.sh`. Restore: see `docs/DEPLOYMENT.md`. |
| `monitoring/prometheus.yml` | Prometheus scrape config for the API `/metrics` endpoint (enable with `PROMETHEUS_ENABLED=true`). |
| `monitoring/grafana-dashboard.json` | Grafana dashboard skeleton: HTTP rate, Celery jobs, videos published, API error rate. Import it in Grafana (Dashboards → Import) and wire the metric names to your real exporter names — they are placeholders until the backend exposes them. |

## Production checklist

- Use `docker-compose.prod.yml` (no exposed DB ports, restart policies).
- Set strong `POSTGRES_PASSWORD`, `JWT_SECRET`, `ENCRYPTION_KEY` in `.env`.
- Terminate TLS at nginx; never expose `:8000`/`:5432`/`:6379` publicly.
- Schedule `backup.sh` and test a restore at least once.
- Point Prometheus/Grafana at the API and confirm the dashboard panels
  populate before relying on them.
