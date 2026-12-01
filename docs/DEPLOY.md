# Развёртывание

Приложение запускается в Docker одной командой и не привязано к конкретному хостингу:
подойдёт любой Linux-сервер (VPS или сервер вуза) с Docker и Docker Compose.

## Что внутри

| Контейнер | Что делает |
|---|---|
| `db` | PostgreSQL 17, данные в томе `pgdata` |
| `backend` | Django + gunicorn; при старте применяет миграции и собирает статику админки |
| `scheduler` | раз в 15 минут рассылает напоминания о мероприятиях и задачах |
| `web` | nginx: отдаёт PWA, проксирует `/api` и `/admin` на backend, раздаёт `/static` и `/media` |

## Первый запуск

1. Установить Docker и скопировать проект на сервер (`git clone`).
2. Создать `.env` из образца и заполнить:
   ```sh
   cp .env.example .env
   ```
   - `DJANGO_SECRET_KEY` - длинная случайная строка;
   - `POSTGRES_PASSWORD` - пароль базы;
   - `DJANGO_ALLOWED_HOSTS` и `DJANGO_CSRF_TRUSTED_ORIGINS` - домен сайта;
   - ключи push: `docker compose run --rm backend python manage.py generate_vapid` и вставить обе строки в `.env`.
3. Запустить:
   ```sh
   docker compose up -d --build
   ```
4. Создать первого администратора:
   ```sh
   docker compose exec backend python manage.py createsuperuser
   ```
5. Открыть сайт, зайти в админку (`/admin/`) и загрузить картинки шевронов (Геймификация - Шевроны на бойцовке).

## HTTPS

Web Push и установка PWA на телефон работают **только по HTTPS**. Контейнер `web` слушает
обычный http (порт `HTTP_PORT`), а сертификат ставится перед ним. Самый простой вариант - Caddy
на сервере, он сам получает сертификат Let's Encrypt:

```
shtab.example.ru {
    reverse_proxy localhost:8080
}
```

(в `.env` тогда `HTTP_PORT=8080`). Пока сертификата нет, поставьте `DJANGO_SECURE_COOKIES=0`,
иначе не получится войти в админку по http.

## Обновление

```sh
git pull
docker compose up -d --build
```

Миграции применяются автоматически при старте backend.

## Резервные копии

```sh
sh scripts/backup.sh
```

Создаёт в `backups/` дамп базы и архив загруженных файлов. Удобно запускать по cron раз в сутки
и забирать копии на другой компьютер.

Восстановление базы из дампа:

```sh
gunzip -c backups/db_ДАТА.sql.gz | docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" "$POSTGRES_DB"'
```

## Полезное

```sh
docker compose logs -f backend      # логи
docker compose exec backend python manage.py send_reminders   # разослать напоминания сейчас
docker compose ps                   # состояние контейнеров
```
