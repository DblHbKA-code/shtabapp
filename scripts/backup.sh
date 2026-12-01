#!/bin/sh
# Резервная копия: база PostgreSQL и загруженные файлы (значки, эмблемы, шевроны).
# Запуск на сервере из папки проекта: sh scripts/backup.sh  (удобно повесить на cron раз в сутки).
# Старые копии удаляйте сами или настройте ротацию на сервере.
set -e
cd "$(dirname "$0")/.."
STAMP=$(date +%Y-%m-%d_%H-%M)
mkdir -p backups
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' | gzip > "backups/db_$STAMP.sql.gz"
docker compose run --rm --no-deps -T --entrypoint tar backend czf - -C /data media > "backups/media_$STAMP.tar.gz"
echo "готово: backups/db_$STAMP.sql.gz, backups/media_$STAMP.tar.gz"
