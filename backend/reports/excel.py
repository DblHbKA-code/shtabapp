"""Выгрузки в Excel: отчёт по одному мероприятию и сводная по группе мероприятий."""

from io import BytesIO

from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .serializers import STATUS_LABELS, get_report, report_state

HEADER_FILL = PatternFill('solid', fgColor='F2D7D5')
BOLD = Font(bold=True)
TITLE = Font(bold=True, size=14)
THIN = Side(style='thin', color='BBBBBB')
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical='top')


def _local(dt):
    return timezone.localtime(dt).replace(tzinfo=None)  # Excel не понимает часовые пояса


def _organizer(event):
    return event.organizer_squad.name if event.organizer_squad_id else 'Штаб'


def _table(ws, start_row, headers, rows, widths):
    for col, (title, width) in enumerate(zip(headers, widths), start=1):
        cell = ws.cell(row=start_row, column=col, value=title)
        cell.font, cell.fill, cell.border, cell.alignment = BOLD, HEADER_FILL, BORDER, WRAP
        current = ws.column_dimensions[get_column_letter(col)].width or 0
        ws.column_dimensions[get_column_letter(col)].width = max(current, width)
    for r, row in enumerate(rows, start=start_row + 1):
        for c, value in enumerate(row, start=1):
            cell = ws.cell(row=r, column=c, value=value)
            cell.border, cell.alignment = BORDER, WRAP
            if hasattr(value, 'hour'):
                cell.number_format = 'DD.MM.YYYY HH:MM'
    ws.freeze_panes = ws.cell(row=start_row + 1, column=1)


def _attended(event, squads=None):
    qs = event.participations.filter(attended=True).select_related('user', 'squad')
    if squads is not None:
        qs = qs.filter(squad__in=squads)
    return sorted(qs, key=lambda p: (p.squad.name if p.squad else '', p.user.last_name, p.user.first_name))


def _save(wb) -> bytes:
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def event_workbook(event) -> bytes:
    report = get_report(event)
    status, _ = report_state(event)
    attended = _attended(event)
    external = report.external_participants if report else 0

    wb = Workbook()
    ws = wb.active
    ws.title = 'Отчёт'
    ws['A1'] = f'Отчёт о мероприятии «{event.title}»'
    ws['A1'].font = TITLE
    info = [
        ('Название', event.title),
        ('Дата и время', f'{_local(event.starts_at):%d.%m.%Y %H:%M} — {_local(event.ends_at):%d.%m.%Y %H:%M}'),
        ('Место проведения', event.location),
        ('Сфера', event.sphere.name),
        ('Организатор', _organizer(event)),
        ('Участников из отрядов', len(attended)),
        ('Внешних участников', external),
        ('Всего участников', len(attended) + external),
        ('Описание', report.description if report else ''),
        ('Ссылки на посты', '\n'.join(report.links) if report else ''),
        ('Статус отчёта', STATUS_LABELS[status]),
    ]
    for i, (label, value) in enumerate(info, start=3):
        ws.cell(row=i, column=1, value=label).font = BOLD
        ws.cell(row=i, column=2, value=value).alignment = WRAP
    ws.column_dimensions['A'].width = 26
    ws.column_dimensions['B'].width = 60

    start = len(info) + 5
    ws.cell(row=start - 1, column=1, value='Список участников').font = BOLD
    _table(ws, start, ['№', 'ФИО', 'Отряд', 'Роль'], [
        (n, p.user.full_name, p.squad.name if p.squad else '—', p.get_role_display())
        for n, p in enumerate(attended, start=1)
    ], [26, 60, 22, 22])
    ws.freeze_panes = None
    return _save(wb)


def summary_workbook(events, filters) -> bytes:
    events = list(events)
    wb = Workbook()

    ws = wb.active
    ws.title = 'Мероприятия'
    rows = []
    for n, e in enumerate(events, start=1):
        report = get_report(e)
        status, overdue = report_state(e)
        attended = len(_attended(e, filters.squads))
        external = report.external_participants if report else 0
        rows.append((
            n, _local(e.starts_at), e.title, e.sphere.name, e.location, _organizer(e),
            attended, external, attended + external,
            STATUS_LABELS[status] + (' (просрочен)' if overdue else ''),
            '\n'.join(report.links) if report else '',
        ))
    _table(ws, 1, ['№', 'Дата', 'Название', 'Сфера', 'Место', 'Организатор', 'Из отрядов',
                   'Внешних', 'Всего', 'Отчёт', 'Ссылки'],
           rows, [5, 17, 36, 18, 28, 18, 11, 10, 9, 18, 40])

    ws = wb.create_sheet('Участники')
    rows = [
        (_local(e.starts_at), e.title, p.user.full_name, p.squad.name if p.squad else '—', p.get_role_display())
        for e in events for p in _attended(e, filters.squads)
    ]
    _table(ws, 1, ['Дата', 'Мероприятие', 'ФИО', 'Отряд', 'Роль'], rows, [17, 36, 34, 18, 20])

    ws = wb.create_sheet('По сферам')
    by_sphere: dict[str, list[int]] = {}
    for e, row in zip(events, wb['Мероприятия'].iter_rows(min_row=2, values_only=True)):
        stat = by_sphere.setdefault(e.sphere.name, [0, 0])
        stat[0] += 1
        stat[1] += row[8]  # «Всего»
    _table(ws, 1, ['Сфера', 'Мероприятий', 'Участников всего'],
           sorted(((k, v[0], v[1]) for k, v in by_sphere.items()), key=lambda r: -r[1]), [24, 14, 18])

    return _save(wb)
