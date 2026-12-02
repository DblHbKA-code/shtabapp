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

Демо-данные для ручной проверки: `admin` становится командиром Штаба, `boec` - командиром «Викинга», добавляются два бойца и три мероприятия (идущее, предстоящее и ожидающее согласования). Повторный запуск ничего не дублирует.

```powershell
backend\.venv\Scripts\python backend\manage.py seed_dev --demo
```

## Тесты и проверки

Всё сразу (тесты, миграции, сборка, линтер), по одной строке на шаг:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\check.ps1
```

Только тесты бэкенда (запускать из `backend`, из корня Django их не находит):

```powershell
cd backend; .venv\Scripts\python manage.py test; cd ..
```

## API

### Вход (этап 0)

| Метод | Путь | Что делает |
|---|---|---|
| POST | `/api/auth/token/` | вход: `username`, `password` → `access`, `refresh` |
| POST | `/api/auth/token/refresh/` | обновление access-токена |
| GET/PATCH | `/api/auth/me/` | профиль, отряд, должности в Штабе, права |
| POST | `/api/auth/change-password/` | смена пароля, снимает флаг `must_change_password` |

### Структура (этап 1)

| Метод | Путь | Кто может | Что делает |
|---|---|---|---|
| GET | `/api/org/squads/` | все | список отрядов |
| POST, PATCH | `/api/org/squads/[id/]` | руководство Штаба | создать или изменить отряд |
| GET | `/api/org/squads/{id}/members/` | все | состав; телефон и логин видят только командный состав и Штаб |
| POST | `/api/org/squads/{id}/members/` | командный состав, Штаб | создать аккаунт бойца → логин и временный пароль |
| PATCH, DELETE | `/api/org/memberships/{id}/` | командный состав, Штаб | сменить должность; исключить из отряда (история сохраняется) |
| GET, POST, DELETE | `/api/org/hq-positions/` | читают все, меняет руководство | должности в Штабе |
| GET | `/api/org/users/?search=` | Штаб, командный состав (только свой отряд) | поиск пользователей |
| POST | `/api/org/users/` | руководство Штаба | аккаунт без отряда |
| POST | `/api/org/users/{id}/reset-password/` | Штаб, командный состав своего отряда | новый временный пароль |
| PATCH | `/api/org/users/{id}/` | Штаб, командный состав своего отряда | правка анкеты (ФИО, телефон, факультет, курс, группа) |
| POST | `/api/org/users/{id}/transfer/` | руководство Штаба | перевод в другой отряд `{squad, position}` |

Командный состав (командир, комиссар, методист, руководитель пресс-службы) назначает и снимает
только руководство Штаба. Командир отряда управляет бойцами и кандидатами.
В отряде можно состоять только в одном одновременно.

### Мероприятия (этап 2)

| Метод | Путь | Что делает |
|---|---|---|
| GET | `/api/events/?scope=upcoming\|past&mine=1&pending=1&sphere=&organizer_squad=&hq=1` | список |
| POST | `/api/events/` | создать черновик (Штаб: руководство и руководители направлений; отряд: командный состав) |
| GET, PATCH, DELETE | `/api/events/{id}/` | карточка с правами текущего пользователя; удалить можно только черновик |
| POST | `/api/events/{id}/submit/` | черновик → опубликовано (Штаб) или на согласование (отряд) |
| POST | `/api/events/{id}/approve/`, `reject/` (`comment`), `cancel/` | согласование и отмена |
| GET, POST | `/api/events/{id}/participants/` | участники; `{}` - записаться самому, `{user_ids}` - заявить бойцов своего отряда |
| DELETE | `/api/events/{id}/participants/{pid}/` | отписаться или убрать участника |
| POST | `/api/events/{id}/attendance/` | `{items: [{id, attended, role}]}` - отметка присутствия после начала |
| GET, POST | `/api/events/{id}/tasks/` | задачи подготовки |
| PATCH, DELETE | `/api/events/tasks/{id}/` | ответственный может менять только статус |
| GET | `/api/events/tasks/mine/` | мои незакрытые задачи |
| GET | `/api/events/spheres/` | сферы (справочник в админке) |

### Отчётность (этап 3)

Общие фильтры: `from`, `to` (ГГГГ-ММ-ДД), `squad`, `sphere`, `events` (id через запятую).
Штаб видит все отряды, командный состав - только свой.

| Метод | Путь | Что делает |
|---|---|---|
| GET | `/api/reports/?state=missing\|draft\|submitted\|returned\|accepted\|overdue` | проведённые мероприятия и состояние их отчётов |
| GET, PATCH | `/api/reports/{event_id}/` | отчёт: `description`, `links`, `external_participants`; участники - из отметок |
| POST | `/api/reports/{event_id}/submit/`, `accept/`, `return/` (`comment`) | сдать, принять, вернуть на доработку |
| GET | `/api/reports/{event_id}/export/?fields=` | Excel по мероприятию: таблица участников |
| GET | `/api/reports/export/?...&fields=` | сводный Excel: листы «Участники», «Мероприятия», «По сферам» |
| GET | `/api/reports/dashboard/?...` | показатели для дашборда |

`fields` - столбцы таблицы участников через запятую: `num`, `event_date`, `event` (только в сводной), `full_name`,
`study_group`, `squad`, `role`, `faculty`, `course`, `phone`. По умолчанию: `num,full_name,study_group`
(в сводной ещё `event_date,event`). Порядок столбцов фиксированный.

Срок сдачи - 3 дня после окончания мероприятия. Принятый отчёт закрывает отметку присутствия.

### Геймификация (этап 4)

| Метод | Путь | Что делает |
|---|---|---|
| GET | `/api/game/profile/{user_id\|me}/` | бойцовка: отряд, должность, баллы (сезон, всё время, баланс - себе и руководству), уровень, место, значки, достижения |
| GET | `/api/game/rating/fighters/?period=season\|all&squad=` | рейтинг бойцов (с кандидатами), равные баллы - общее место |
| GET | `/api/game/rating/squads/?period=` | рейтинг отрядов: баллы бойцов в составе отряда + начисления, на бойца |
| POST | `/api/game/adjustments/` | `{user\|squad, amount, comment}` - ручное начисление (руководство) |
| GET | `/api/game/looks/` | персонализация: баланс, каталог, надетое, места и раскладка значков |
| POST | `/api/game/looks/{id}/buy/`, `/equip/` | купить (сразу надевается) или надеть элемент |
| POST | `/api/game/looks/unequip/{kind}/` | снять элемент вида kind |
| POST | `/api/game/looks/badges/` | `{event_ids}` - какие значки мероприятий носить на куртке |
| GET, POST | `/api/game/semesters/?squad=` | целина отряда (командный состав, Штаб) |
| PATCH, DELETE | `/api/game/semesters/{id}/` | изменить семестр, `participants` - кто отработал |
| POST, DELETE | `/api/game/ex-patches/[id/]` | присвоить или снять экс-нашивку (руководство Штаба) |
| POST, DELETE | `/api/events/{id}/badge/` | значок мероприятия (multipart `image`, до 2 МБ) |
| POST, DELETE | `/api/org/squads/{id}/emblem/` | эмблема отряда |

Уровни, достижения, каталог персонализации и картинки шевронов (РСО, регион, Штаб) настраиваются в админке (раздел «Геймификация»). Бойцовка рисуется по «Положению о символике и атрибутике РСО».

### Уведомления (этап 5)

| Метод | Путь | Что делает |
|---|---|---|
| GET | `/api/notifications/` | последние 50 уведомлений и число непрочитанных |
| POST | `/api/notifications/read/` | `{ids}` - отметить прочитанными, без ids - все |
| GET | `/api/notifications/push/key/` | включён ли push и открытый VAPID-ключ |
| POST, DELETE | `/api/notifications/push/subscription/` | подписать или отписать это устройство |
| GET | `/api/assistant/` | приветствие, подсказки и ответы на кнопки Помощника Штаба |

Уведомляем о новых мероприятиях, записи командиром, отмене, задачах; напоминания (мероприятие в ближайшие сутки,
срок задачи завтра) рассылает `manage.py send_reminders` (в Docker - контейнер `scheduler`).
Ключи push: `manage.py generate_vapid`, вставить в `backend/.env` (разработка) или `.env` (Docker).

## Развёртывание

Docker Compose: PostgreSQL, Django, планировщик напоминаний, nginx с PWA. Инструкция: [docs/DEPLOY.md](docs/DEPLOY.md).

## Переменные окружения (продакшен)

`DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`.
