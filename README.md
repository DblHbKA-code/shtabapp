# Штаб СО КубГАУ

Веб-приложение (PWA) для Штаба студенческих отрядов КубГАУ: мероприятия, отряды, отчётность, виртуальная бойцовка.
Техническое задание: [docs/TZ.md](docs/TZ.md).

- `backend/`: Django 5 + Django REST Framework, JWT-аутентификация
- `frontend/`: React + TypeScript + Vite + Mantine, PWA

## Первый запуск

Нужны Python 3.12+ и Node.js 20+.

```powershell
# Бэкенд
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py seed_dev   # тестовые пользователи, только для разработки

# Фронтенд
cd ..\frontend
npm install
```

## Запуск в разработке

Два терминала:

```powershell
backend\.venv\Scripts\python backend\manage.py runserver
```

```powershell
npm --prefix frontend run dev
```

Приложение: http://localhost:5173. Админка Django: http://localhost:8000/admin/.
Vite проксирует `/api`, `/admin` и `/media` на Django, поэтому из фронтенда всё работает по одному адресу.

### Тестовые пользователи (`seed_dev`)

| Логин | Кто |
|---|---|
| `admin` | суперпользователь, есть доступ в админку |
| `boec` | обычный пользователь с временным паролем: при входе попросит сменить пароль |

Пароли в репозитории не хранятся. Задайте их в `backend/.env` (образец в `backend/.env.example`),
иначе `seed_dev` сгенерирует случайные пароли и напечатает их в консоль.
Повторный `seed_dev` сбрасывает этим пользователям пароли. На продакшене команда не запускается (`DEBUG=False`).

## Тесты и проверки

```powershell
backend\.venv\Scripts\python backend\manage.py test
```

```powershell
npm --prefix frontend run build
```

## API (этап 0)

| Метод | Путь | Что делает |
|---|---|---|
| POST | `/api/auth/token/` | вход: `username`, `password` → `access`, `refresh` |
| POST | `/api/auth/token/refresh/` | обновление access-токена |
| GET/PATCH | `/api/auth/me/` | профиль текущего пользователя |
| POST | `/api/auth/change-password/` | смена пароля, снимает флаг `must_change_password` |

## Переменные окружения (продакшен)

`DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`.
