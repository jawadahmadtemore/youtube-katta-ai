#!/usr/bin/env bash
# YouTube AI Autopilot — PostgreSQL backup script (pg_dump).
# Usage:  ./infra/backup.sh            (uses .env / docker compose defaults)
#         BACKUP_DIR=/var/backups/yt ./infra/backup.sh
# Restores: see docs/DEPLOYMENT.md — psql < backup file, or pg_restore.
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-./backups}"
POSTGRES_USER="${POSTGRES_USER:-postgres}"
POSTGRES_DB="${POSTGRES_DB:-youtube_autopilot}"
# Set DB_HOST=localhost when postgres runs outside Docker; default is the compose service.
DB_HOST="${DB_HOST:-db}"

mkdir -p "$BACKUP_DIR"
STAMP="$(date +%Y%m%d-%H%M%S)"
OUT="$BACKUP_DIR/youtube_autopilot-$STAMP.sql.gz"

if command -v docker >/dev/null 2>&1 && docker compose ps db >/dev/null 2>&1; then
  docker compose exec -T db pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" | gzip > "$OUT"
else
  PGPASSWORD="${POSTGRES_PASSWORD:-postgres}" pg_dump -h "$DB_HOST" -U "$POSTGRES_USER" -d "$POSTGRES_DB" | gzip > "$OUT"
fi

echo "Backup written: $OUT"
# Keep the last 14 backups.
ls -t "$BACKUP_DIR"/youtube_autopilot-*.sql.gz 2>/dev/null | tail -n +15 | xargs -r rm --
echo "Old backups pruned (kept 14)."
