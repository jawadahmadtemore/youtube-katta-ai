# Deployment

## Docker (recommended)

```bash
cp .env.example .env   # fill in JWT_SECRET, ENCRYPTION_KEY, AI keys, Google OAuth
docker compose up --build -d
docker compose exec api alembic upgrade head
docker compose logs -f api worker
```

Production override — no exposed database ports, restart policies:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

## Cloud options

| Option | Notes |
|---|---|
| Any VPS (Hetzner, DigitalOcean, Oracle free tier) | Docker Compose as above; put nginx (`infra/nginx.conf`) in front, TLS via certbot. Cheapest for 24/7 worker. |
| Render | Web Service (API) + Background Worker (Celery) + Postgres + Redis. Free tiers sleep — a paid worker is needed for reliable scheduled publishing. |
| Railway / Fly.io | Similar to Render; use the provided Dockerfiles. |
| Kubernetes | Not included — the Compose stack is the supported path for v0.1.0. |

Whichever host you choose: the API, worker, Postgres and Redis must all
run, or jobs will sit in `pending` and uploads will fail.

## Migrations

Migrations run with Alembic inside the API container:

```bash
docker compose exec api alembic upgrade head
# Local:
alembic upgrade head
```

Apply migrations **before** starting the new API/worker version. Back up
first (below).

## Backup & recovery

Backup (nightly cron recommended):

```bash
./infra/backup.sh
# cron: 0 2 * * * /path/to/repo/infra/backup.sh
```

Restore:

```bash
# Stop the API/worker first, then:
gunzip -c backups/youtube_autopilot-YYYYMMDD-HHMMSS.sql.gz | docker compose exec -T db psql -U postgres -d youtube_autopilot
# Local postgres:
gunzip -c backups/youtube_autopilot-YYYYMMDD-HHMMSS.sql.gz | psql -U postgres -d youtube_autopilot
```

Also back up `media/` (or your S3/R2 bucket) — the database holds
references, not the files. Test a restore at least once before relying
on backups.

## Environment checklist (production)

- [ ] Strong `POSTGRES_PASSWORD`, `JWT_SECRET`, `ENCRYPTION_KEY`
- [ ] `ENVIRONMENT=production`, `LOG_LEVEL=INFO`
- [ ] Real `GOOGLE_CLIENT_ID/SECRET`, `YOUTUBE_API_KEY`, redirect URI
      matches the production domain exactly
- [ ] `NEXT_PUBLIC_API_URL` points at the public API URL; CORS allows
      only the frontend origin
- [ ] TLS via nginx + certbot; ports 5432/6379 not exposed publicly
- [ ] `S3_*` set (or a backed-up `media/` volume) for durable storage
- [ ] `backup.sh` on a nightly cron; restore tested
- [ ] Prometheus/Grafana wired (`infra/monitoring/`) if monitoring is wanted

## Rollback

```bash
docker compose exec api alembic downgrade -1   # only if the migration is reversible
git checkout <previous-tag> && docker compose up -d --build
```
