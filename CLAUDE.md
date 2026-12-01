# Штаб СО КубГАУ — памятка для Claude

PWA для Штаба студенческих отрядов КубГАУ. Django + DRF бэкенд, React + TS фронтенд.
ТЗ: `docs/TZ.md` (читать только нужный раздел). Описание API: `README.md` (раздел «API»).
Общение, интерфейс, коммиты — на русском.

## Статус этапов
- [x] 0 Каркас: JWT-вход, обязательная смена временного пароля, PWA
- [x] 1 Структура: 9 отрядов (миграция `org/0003`), должности Штаба, состав, выдача аккаунтов. Импорт из Excel убран по решению пользователя — не возвращать
- [x] 2 Мероприятия: согласование, запись, отметка присутствия, задачи
- [x] 3 Отчётность: один отчёт на мероприятие от организатора, срок 3 дня, проверка теми же, кто согласует; принятый отчёт закрывает отметки; дашборд; выгрузка **только Excel** (по мероприятию или сводная по фильтру/выбранным), Word не нужен. В Excel **никаких шапок** — сразу таблица; столбцы участников выбираются (`fields`), по умолчанию «№ ФИО Группа» (Группа = учебная группа, `User.study_group`)
- [ ] 4 Геймификация: виртуальная бойцовка (значки мероприятий, дизайн загружает организатор), баллы автоматически по отметке присутствия, рейтинги бойцов и отрядов, достижения, уровни, магазин наград
- [ ] 5 PWA-доводка, push, деплой

## Карта кода
```
backend/
  config/settings.py      настройки из env, JWT, CORS
  accounts/               User (ФИО, must_change_password), services.py: create_account/generate_username/reset_password
                          management/commands/seed_dev.py — тестовые пользователи и демо-данные
  org/                    Squad, Membership (один активный отряд), HQPosition
                          permissions.py — is_hq_leadership / is_hq_staff / commanded_squad_ids / can_manage_squad
  events/                 Sphere, Event, Participation, EventTask
                          permissions.py — все правила доступа к мероприятиям (докстринг сверху)
                          views.py — EventViewSet: submit/approve/reject/cancel, participants, attendance, tasks
  reports/                Report (OneToOne с Event; участники не хранятся — берутся из отметок)
                          permissions.py — правила; stats.py — Filters (период/отряд/сфера/ids, область видимости) и dashboard()
                          excel.py — event_workbook / summary_workbook; views.py — /api/reports/{event_id}/...
  gamification/           пустая заготовка под этап 4
frontend/src/
  api.ts                  fetch-обёртка: токены, автообновление, ApiError, apiDownload
  auth.tsx                AuthProvider, useAuth, тип Me (permissions с бэкенда), canManageSquad
  types.ts                все типы API и справочники (DIRECTIONS, POSITIONS, HQ_ROLES, ...)
  format.ts               даты по-русски, datetime-local <-> ISO
  pages/                  страницы; components/ — модалки и секции
```

## Правила доступа (кратко)
- Руководство Штаба (командир, комиссар, методист, рук. пресс-службы) и суперпользователь могут всё.
- Командный состав отряда назначает только руководство Штаба; командир управляет бойцами и кандидатами своего отряда.
- Мероприятия Штаба создают руководство и руководители направлений (публикуются сразу); отрядные — командный состав, согласует Штаб.
- Присутствие отмечает командный состав своего отряда после начала мероприятия; на мероприятиях Штаба — также сотрудники Штаба.
- Фронтенд берёт права из `/api/auth/me/` (`permissions`) и `event.permissions`; бэкенд проверяет всё сам.

## Команды
Проверка всего одной командой (тесты + миграции + сборка + линтер, короткий вывод):
```powershell
powershell -ExecutionPolicy Bypass -File scripts\check.ps1
```
- Тесты Django запускать **из `backend/`**, из корня Django их не находит.
- Демо-данные для ручной проверки: `backend\.venv\Scripts\python backend\manage.py seed_dev --demo` (не писать разовые скрипты в shell).
- Серверы для браузера: `.claude/launch.json` (`backend` на 8000, `frontend` на 5173, Vite проксирует `/api`, `/admin`, `/media`).
- В PowerShell-сессиях Claude `node` может не быть в PATH: `$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')`.

## Подводные камни
- Пароли только в `backend/.env` (в git не попадает). Не писать пароли в код, README и коммиты — push с ними блокируется.
- В обработчиках React читать `e.currentTarget.value` до `setState(fn)`: внутри updater `currentTarget` уже `null`.
- Формы с начальными данными: инициализировать `useState` из props и монтировать по `key`, без `useEffect` + `setState`.
- Queryset с `annotate(Count)` теряет `Meta.ordering` — задавать `order_by` явно (иначе предупреждение пагинации).
- Справочники, которые должны быть и на проде (отряды, сферы), — через data-миграции, не через seed.
- Недоступный объект отдаёт 404, а не 403 (не раскрываем существование).
- `.ps1` с кириллицей сохранять в UTF-8 **с BOM**, иначе Windows PowerShell 5.1 ломает разбор.
- `[IO.File]` в PowerShell берёт относительные пути от своей папки, а не от текущей — правки файлов делать через Edit.
- Флаги прав для интерфейса (`event.permissions`) должны учитывать те же блокировки, что и бэкенд (`participants_locked`).
- Нет OneToOne-отчёта: `getattr(event, 'report', None)` безопасен (исключение — подкласс AttributeError).

## Рабочий процесс
- Пользователь — единственный разработчик; работаем в `main`, коммит и push — когда пользователь просит.
- Перед новым этапом задать уточняющие вопросы по неясным местам ТЗ; принятые самостоятельно решения перечислять в итоге.
- После изменений: `scripts\check.ps1`, затем проверка в браузере по ключевому сценарию.
- Обновлять этот файл, когда завершается этап или появляется новое правило.
