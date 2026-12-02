"""Когда и кого уведомлять (мероприятия и задачи).

Функции вызываются из views мероприятий; напоминания - из команды send_reminders.
"""

from datetime import timedelta

from django.utils import timezone

from events.models import Event, EventTask, Participation
from org.models import Membership

from .models import Notification
from .services import notify

K = Notification.Kind


def _when(event: Event) -> str:
    return timezone.localtime(event.starts_at).strftime('%d.%m в %H:%M')


def event_published(event: Event, actor=None) -> int:
    """Новое мероприятие: бойцам, которые могут на него записаться."""
    members = Membership.objects.filter(is_active=True)
    if event.organizer_squad_id and not event.open_to_all_squads:
        members = members.filter(squad_id=event.organizer_squad_id)
    users = set(members.values_list('user_id', flat=True)) - {getattr(actor, 'pk', None)}
    organizer = event.organizer_squad.name if event.organizer_squad_id else 'Штаб'
    return notify(users, K.EVENT_NEW, f'Новое мероприятие: {event.title}',
                  f'{_when(event)}, {event.location}. Организатор: {organizer}.', f'/events/{event.id}')


def participants_registered(event: Event, participations, actor) -> int:
    """Командир заявил бойцов - каждому сообщить (кроме самого себя)."""
    users = {p.user_id for p in participations} - {actor.pk}
    return notify(users, K.EVENT_REGISTERED, f'Вас записали: {event.title}',
                  f'{_when(event)}, {event.location}.', f'/events/{event.id}')


def event_cancelled(event: Event, actor=None) -> int:
    users = set(event.participations.values_list('user_id', flat=True)) - {getattr(actor, 'pk', None)}
    return notify(users, K.EVENT_CANCELLED, f'Мероприятие отменено: {event.title}',
                  f'Было запланировано на {_when(event)}.', f'/events/{event.id}')


def task_assigned(task: EventTask, actor) -> int:
    if not task.assignee_id or task.assignee_id == actor.pk:
        return 0
    due = f' Срок: {task.due_date:%d.%m}.' if task.due_date else ''
    return notify([task.assignee_id], K.TASK_ASSIGNED, f'Новая задача: {task.title}',
                  f'Мероприятие «{task.event.title}».{due}', f'/events/{task.event_id}')


def cleanup_notifications(now=None) -> int:
    """Чистка ленты: прочитанные старше 60 дней и любые старше 180 удаляются (таблица не растёт вечно)."""
    now = now or timezone.now()
    old_read = Notification.objects.filter(read_at__isnull=False, created_at__lt=now - timedelta(days=60))
    very_old = Notification.objects.filter(created_at__lt=now - timedelta(days=180))
    deleted = old_read.delete()[0]
    return deleted + very_old.delete()[0]


def send_reminders(now=None) -> int:
    """Напоминания: мероприятие начнётся в ближайшие сутки, срок задачи завтра."""
    now = now or timezone.now()
    sent = 0
    soon = Event.objects.filter(status=Event.Status.PUBLISHED, starts_at__gt=now,
                                starts_at__lte=now + timedelta(hours=24))
    for event in soon:
        users = Participation.objects.filter(event=event).values_list('user_id', flat=True)
        sent += notify(users, K.EVENT_REMINDER, f'Скоро: {event.title}',
                       f'{_when(event)}, {event.location}.', f'/events/{event.id}', key=f'event-reminder-{event.id}')

    tomorrow = timezone.localdate(now) + timedelta(days=1)
    tasks = EventTask.objects.filter(due_date=tomorrow, assignee__isnull=False).exclude(
        status=EventTask.Status.DONE).exclude(event__status=Event.Status.CANCELLED).select_related('event')
    for task in tasks:
        sent += notify([task.assignee_id], K.TASK_DUE, f'Завтра срок: {task.title}',
                       f'Мероприятие «{task.event.title}».', f'/events/{task.event_id}',
                       key=f'task-due-{task.id}-{tomorrow}')
    return sent
