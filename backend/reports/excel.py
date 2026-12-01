"""Выгрузки в Excel: таблица участников мероприятия и сводная по группе мероприятий.

Без «шапок»: каждый лист - сразу таблица с заголовками столбцов в первой строке.
Столбцы таблицы участников выбираются параметром fields (ключи из PARTICIPANT_FIELDS).
"""

from io import BytesIO

from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from rest_framework.exceptions import ValidationError

from .serializers import STATUS_LABELS, get_report, report_state

HEADER_FILL = PatternFill('solid', fgColor='F2D7D5')
BOLD = Font(bold=True)
THIN = Side(style='thin', color='BBBBBB')
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical='top')


def _local(dt):
    return timezone.localtime(dt).replace(tzinfo=None)  # Excel не понимает часовые пояса


# ключ -> (заголовок, ширина, значение(номер, участие)); порядок здесь = порядок столбцов
PARTICIPANT_FIELDS = {
    'num': ('№', 5, lambda n, p: n),
    'event_date': ('Дата', 17, lambda n, p: _local(p.event.starts_at)),
    'event': ('Мероприятие', 36, lambda n, p: p.event.title),
    'full_name': ('ФИО', 34, lambda n, p: p.user.full_name),
    'study_group': ('Группа', 14, lambda n, p: p.user.study_group),
    'squad': ('Отряд', 18, lambda n, p: p.squad.name if p.squad else ''),
    'role': ('Роль', 20, lambda n, p: p.get_role_display()),
    'faculty': ('Факультет', 24, lambda n, p: p.user.faculty),
    'course': ('Курс', 7, lambda n, p: p.user.course),
    'phone': ('Телефон', 18, lambda n, p: p.user.phone),
}
EVENT_DEFAULT_FIELDS = ['num', 'full_name', 'study_group']
SUMMARY_DEFAULT_FIELDS = ['num', 'event_date', 'event', 'full_name', 'study_group']
EVENT_ONLY_EXCLUDED = {'event', 'event_date'}  # в выгрузке одного мероприятия не нужны


def parse_fields(value: str | None, default: list[str], *, single_event: bool) -> list[str]:
    if not value:
        return default
    requested = {f.strip() for f in value.split(',') if f.strip()}
    allowed = set(PARTICIPANT_FIELDS) - (EVENT_ONLY_EXCLUDED if single_event else set())
    unknown = requested - allowed
    if unknown:
        raise ValidationError({'fields': f'Неизвестные столбцы: {", ".join(sorted(unknown))}.'})
    return [key for key in PARTICIPANT_FIELDS if key in requested]


def _table(ws, headers, rows, widths):
    for col, (title, width) in enumerate(zip(headers, widths), start=1):
        cell = ws.cell(row=1, column=col, value=title)
        cell.font, cell.fill, cell.border, cell.alignment = BOLD, HEADER_FILL, BORDER, WRAP
        ws.column_dimensions[get_column_letter(col)].width = width
    for r, row in enumerate(rows, start=2):
        for c, value in enumerate(row, start=1):
            cell = ws.cell(row=r, column=c, value=value)
            cell.border, cell.alignment = BORDER, WRAP
            if hasattr(value, 'hour'):
                cell.number_format = 'DD.MM.YYYY HH:MM'
    ws.freeze_panes = 'A2'


def _participants_table(ws, participations, fields):
    spec = [PARTICIPANT_FIELDS[f] for f in fields]
    _table(
        ws,
        [title for title, _, _ in spec],
        [[get(n, p) for _, _, get in spec] for n, p in enumerate(participations, start=1)],
        [width for _, width, _ in spec],
    )


def _attended(events, squads=None):
    from events.models import Participation

    qs = Participation.objects.filter(event__in=events, attended=True).select_related('user', 'squad', 'event')
    if squads is not None:
        qs = qs.filter(squad__in=squads)
    return sorted(qs, key=lambda p: (p.event.starts_at, p.event_id, p.user.last_name, p.user.first_name))


def _save(wb) -> bytes:
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def event_workbook(event, fields: list[str]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = 'Участники'
    _participants_table(ws, _attended([event]), fields)
    return _save(wb)


def summary_workbook(events, filters, fields: list[str]) -> bytes:
    events = list(events)
    attended = _attended(events, filters.squads)
    counts: dict[int, int] = {}
    for p in attended:
        counts[p.event_id] = counts.get(p.event_id, 0) + 1

    wb = Workbook()
    ws = wb.active
    ws.title = 'Участники'
    _participants_table(ws, attended, fields)

    ws = wb.create_sheet('Мероприятия')
    rows = []
    for n, e in enumerate(events, start=1):
        report = get_report(e)
        status, overdue = report_state(e)
        external = report.external_participants if report else 0
        rows.append((
            n, _local(e.starts_at), e.title, e.sphere.name, e.location,
            e.organizer_squad.name if e.organizer_squad_id else 'Штаб',
            counts.get(e.id, 0), external, counts.get(e.id, 0) + external,
            STATUS_LABELS[status] + (' (просрочен)' if overdue else ''),
            '\n'.join(report.links) if report else '',
        ))
    _table(ws, ['№', 'Дата', 'Название', 'Сфера', 'Место', 'Организатор', 'Из отрядов',
                'Внешних', 'Всего', 'Отчёт', 'Ссылки'],
           rows, [5, 17, 36, 18, 28, 18, 11, 10, 9, 18, 40])

    ws = wb.create_sheet('По сферам')
    by_sphere: dict[str, list[int]] = {}
    for e, row in zip(events, rows):
        stat = by_sphere.setdefault(e.sphere.name, [0, 0])
        stat[0] += 1
        stat[1] += row[8]  # «Всего»
    _table(ws, ['Сфера', 'Мероприятий', 'Участников всего'],
           sorted(((k, v[0], v[1]) for k, v in by_sphere.items()), key=lambda r: -r[1]), [24, 14, 18])
    return _save(wb)
