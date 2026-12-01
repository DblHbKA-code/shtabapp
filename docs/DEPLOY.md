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

## Проверка с телефона по Wi-Fi (основной способ, пока нет сервера)

Телефон и компьютер в одной сети, приложение в Docker (`docker compose up -d`):

1. Узнать адрес компьютера (`ipconfig`, например `192.168.0.56`) и добавить его в `.env`:
   в `DJANGO_ALLOWED_HOSTS` и как `http://192.168.0.56:8088` в `DJANGO_CSRF_TRUSTED_ORIGINS`, затем `docker compose up -d`.
2. Один раз разрешить порт (PowerShell от администратора):
   `New-NetFirewallRule -DisplayName "Shtab test 8088" -Direction Inbound -Protocol TCP -LocalPort 8088 -Profile Private -Action Allow`
3. На телефоне открыть `http://192.168.0.56:8088`.

Это http, поэтому установка PWA и push по умолчанию не работают. На Android их можно включить:
`chrome://flags/#unsafely-treat-insecure-origin-as-secure` → вписать адрес → Enabled → перезапустить Chrome.

## Тестовый доступ из интернета (без сервера)

Приложение можно временно открыть в интернет прямо с компьютера, с HTTPS (нужно для PWA и push):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\tunnel.ps1                  # через SSH (localhost.run)
powershell -ExecutionPolicy Bypass -File scripts\tunnel.ps1 -Via cloudflare  # через Cloudflare quick tunnel
```

Скрипт поднимает Docker и печатает адрес вида `https://....lhr.life` (или `....trycloudflare.com`).
Адрес меняется при каждом запуске; домены уже разрешены в `.env` (`DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`).
Пока окно открыто, сайт доступен всем, у кого есть адрес, поэтому после проверки закрывайте его (Ctrl+C).

Если туннель не подключается или работает медленно, проверьте VPN/прокси-клиенты (например, Happ в режиме TUN):
они могут пускать трафик туннеля через свой сервер. Cloudflare требует исходящий TCP/UDP на порт 7844.

## Полезное

```sh
docker compose logs -f backend      # логи
docker compose exec backend python manage.py send_reminders   # разослать напоминания сейчас
docker compose ps                   # состояние контейнеров
```
