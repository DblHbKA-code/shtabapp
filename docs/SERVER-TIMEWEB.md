# Установка на сервер Timeweb Cloud

Пошагово, от покупки до работающего сайта. Блоки `powershell` выполняются на своём компьютере,
блоки `sh` - на сервере. Вместо `shtab.example.ru` подставьте свой домен, вместо `IP` - адрес сервера.
Названия пунктов в панели Timeweb могут отличаться.

## 1. Ключ для входа

На своём компьютере (если ключа ещё нет):

```powershell
ssh-keygen -t ed25519
```

```powershell
Get-Content $HOME\.ssh\id_ed25519.pub
```

Выведенную строку (это открытая часть, её можно передавать) добавьте в панели при создании сервера.

## 2. Сервер и домен

В [панели Timeweb Cloud](https://timeweb.cloud) создайте облачный сервер:

- Ubuntu 24.04;
- регион **в России** (персональные данные студентов, 152-ФЗ);
- 2 vCPU, 4 ГБ памяти, 40-50 ГБ NVMe;
- **публичный IPv4**;
- SSH-ключ из шага 1;
- резервные копии диска, если устраивает цена.

Купите домен (там же или у другого регистратора) и создайте DNS-запись типа `A`: домен → IP сервера.
Запись начинает действовать не сразу, иногда через несколько часов.

## 3. Подготовка сервера

```powershell
ssh root@IP
```

```sh
apt update && apt upgrade -y
apt install -y docker.io docker-compose-v2 docker-buildx caddy git ufw
ufw allow OpenSSH
ufw allow 80
ufw allow 443
ufw --force enable
```

## 4. Код

Репозиторий закрытый, поэтому серверу нужен свой ключ только на чтение:

```sh
ssh-keygen -t ed25519 -N "" -f ~/.ssh/id_ed25519
cat ~/.ssh/id_ed25519.pub
```

Строку добавьте на GitHub: репозиторий → Settings → Deploy keys → Add deploy key (без права записи).

```sh
git clone git@github.com:DblHbKA-code/shtabapp.git /opt/shtabapp
cd /opt/shtabapp
```

## 5. Настройки (`.env`)

```sh
cp .env.example .env
chmod 600 .env
openssl rand -base64 48    # значение для DJANGO_SECRET_KEY
openssl rand -hex 24       # значение для POSTGRES_PASSWORD
nano .env
```

| Переменная | Значение |
|---|---|
| `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD` | сгенерированные выше |
| `DJANGO_ALLOWED_HOSTS` | `shtab.example.ru,localhost,127.0.0.1,web` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://shtab.example.ru` |
| `DJANGO_SECURE_COOKIES` | `1` |
| `HTTP_PORT` | `127.0.0.1:8080` |
| `VAPID_SUBJECT` | `mailto:` и рабочая почта Штаба |

`127.0.0.1:` в `HTTP_PORT` обязательно: Docker открывает порты в обход `ufw`, а так приложение
доступно снаружи только через HTTPS. Без `127.0.0.1` в списке хостов контейнер `backend` не пройдёт
проверку здоровья и сайт не запустится; `web` нужен оповещению о сбое (шаг 9).
Секреты сервера свои, с компьютера разработки не переносятся.

Ключи push (две выведенные строки вставить в `.env`):

```sh
docker compose build
docker compose run --rm backend python manage.py generate_vapid
nano .env
```

Если образы не скачиваются из-за ограничений Docker Hub, укажите зеркало и повторите:

```sh
echo '{"registry-mirrors": ["https://dockerhub.timeweb.cloud"]}' > /etc/docker/daemon.json
systemctl restart docker
```

## 6. Запуск

```sh
docker compose up -d --build
docker compose ps
docker compose exec backend python manage.py createsuperuser
```

`seed_dev` на сервере не запускать: это демо-данные. Справочники создаются сами миграциями.

## 7. HTTPS

```sh
nano /etc/caddy/Caddyfile
```

Заменить всё содержимое на:

```
shtab.example.ru {
    reverse_proxy 127.0.0.1:8080
}
```

```sh
systemctl reload caddy
```

Caddy сам получит и будет продлевать сертификат (домен к этому моменту должен указывать на сервер).
Откройте `https://shtab.example.ru` и `https://shtab.example.ru/admin/`, в админке загрузите
картинки шевронов. С телефона добавьте сайт на экран «Домой» и включите уведомления.

## 8. Резервные копии

```sh
sh scripts/backup.sh
crontab -e
```

Строка для ежедневной копии в 3:00 (время сервера):

```
0 3 * * * cd /opt/shtabapp && sh scripts/backup.sh >> /var/log/shtab-backup.log 2>&1
```

Копии на том же сервере не спасут при его потере: раз в неделю забирайте их к себе.

```powershell
scp -r root@IP:/opt/shtabapp/backups $HOME\shtab-backups
```

## 9. Оповещение о сбое (по желанию)

Заполните `ALERT_*` в `.env` и выполните `docker compose --profile monitor up -d`.
Эта проверка живёт на самом сервере и не сообщит, если выключился он целиком.

## Обновление

```sh
cd /opt/shtabapp
sh scripts/backup.sh
git pull
docker compose up -d --build
```
