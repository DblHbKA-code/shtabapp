"""Кто что может с мероприятиями.

- Мероприятия Штаба создают руководство Штаба и руководители направлений,
  они публикуются без согласования.
- Отрядные мероприятия создаёт командный состав отряда, их согласовывает Штаб
  (руководство или руководители направлений).
- Записать бойцов и отметить их присутствие может командный состав их отряда.
  На мероприятиях Штаба отмечать может и любой сотрудник Штаба.
"""

from org.models import HQPosition
from org.permissions import commanded_squad_ids, is_hq_leadership, is_hq_staff

from .models import Event


def is_direction_head(user) -> bool:
    return user.is_authenticated and user.hq_positions.filter(
        is_active=True, role=HQPosition.Role.DIRECTION_HEAD,
    ).exists()


def can_create_hq_events(user) -> bool:
    return is_hq_leadership(user) or is_direction_head(user)


def can_review_events(user) -> bool:
    return is_hq_leadership(user) or is_direction_head(user)


def can_edit_event(user, event: Event) -> bool:
    if event.status == Event.Status.CANCELLED:
        return False
    if is_hq_leadership(user) or event.created_by_id == user.pk:
        return True
    if event.is_hq_event:
        return is_direction_head(user)
    return event.organizer_squad_id in commanded_squad_ids(user)


def can_view_event(user, event: Event) -> bool:
    if event.status in (Event.Status.PUBLISHED, Event.Status.CANCELLED):
        return True
    return (
        can_edit_event(user, event)
        or event.created_by_id == user.pk
        or (event.status == Event.Status.PENDING and can_review_events(user))
        or is_hq_staff(user)
    )


def can_manage_tasks(user, event: Event) -> bool:
    if can_edit_event(user, event):
        return True
    return event.is_hq_event and is_hq_staff(user)


def participants_locked(event: Event) -> bool:
    """После принятия отчёта список участников и отметки окончательные."""
    report = getattr(event, 'report', None)  # нет отчёта - getattr вернёт None
    return report is not None and report.status == 'accepted'


def can_mark_attendance(user, event: Event, squad_id: int | None) -> bool:
    """Отметить присутствие участника из отряда squad_id (None - участник без отряда)."""
    if event.status != Event.Status.PUBLISHED or not event.has_started or participants_locked(event):
        return False
    if is_hq_leadership(user):
        return True
    if event.is_hq_event and is_hq_staff(user):
        return True
    return squad_id is not None and squad_id in commanded_squad_ids(user)


def can_register_squad_members(user, event: Event, squad_id: int) -> bool:
    """Командный состав заявляет бойцов своего отряда."""
    if event.status != Event.Status.PUBLISHED or participants_locked(event):
        return False
    if event.registration_mode == Event.RegistrationMode.SELF:
        return False
    if not event.open_to_all_squads and event.organizer_squad_id not in (None, squad_id):
        return False
    return is_hq_leadership(user) or squad_id in commanded_squad_ids(user)
