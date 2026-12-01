"""Кто что может с отчётами.

- Пишет и сдаёт отчёт организатор: тот, кто может редактировать мероприятие
  (командный состав отряда-организатора; для мероприятий Штаба — создатель,
  руководство и руководители направлений). Только после окончания мероприятия.
- Принимает или возвращает отчёт тот же круг, что согласует мероприятия.
- Принятый отчёт закрывает отметку присутствия: участники в нём окончательные.
- Сводки и выгрузки: Штаб — по всем отрядам, командный состав — по своему отряду.
"""

from events.models import Event
from events.permissions import can_edit_event, can_review_events
from org.permissions import commanded_squad_ids, is_hq_staff


def can_write_report(user, event: Event) -> bool:
    return event.status == Event.Status.PUBLISHED and event.has_ended and can_edit_event(user, event)


def can_review_reports(user) -> bool:
    return can_review_events(user)


def stats_squad_scope(user) -> set[int] | None:
    """None — видит все отряды; set — только эти; пустой set — нет доступа."""
    if is_hq_staff(user):
        return None
    return commanded_squad_ids(user)
