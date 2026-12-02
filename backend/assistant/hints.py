"""Помощник Штаба: что сказать пользователю и что ответить на кнопки.

Всё на правилах: тексты собираются из тех же данных и прав, что и экраны приложения,
наружу ничего не отправляется. Характер: на «ты», коротко, строгий, но свой.
"""

from datetime import timedelta

from django.utils import timezone

from events.models import Event, EventTask, Participation
from events.permissions import can_create_hq_events, can_register_squad_members, can_review_events
from events.serializers import self_registration_error
from gamification.scoring import earned, level_for, user_stats
from org.permissions import commanded_squad_ids
from reports.serializers import report_state

LIMIT = 5


def _when(event) -> str:
    return timezone.localtime(event.starts_at).strftime('%d.%m в %H:%M')


def _link(label: str, to: str) -> dict:
    return {'label': label, 'to': to}


def _event_link(event) -> dict:
    return _link(f'{event.title}, {_when(event)}', f'/events/{event.id}')


def _topic(key: str, label: str, reply: str, links=()) -> dict:
    return {'key': key, 'label': label, 'reply': reply, 'links': list(links)}


def build(user) -> dict:
    now = timezone.now()
    upcoming = list(Event.objects.filter(status=Event.Status.PUBLISHED, starts_at__gt=now)
                    .select_related('organizer_squad', 'report').order_by('starts_at', 'id')[:30])
    mine = set(Participation.objects.filter(user=user, event__in=upcoming).values_list('event_id', flat=True))
    available = [e for e in upcoming if e.id not in mine and not self_registration_error(user, e)
                 and (e.capacity is None or e.participations.count() < e.capacity)]
    registered = [e for e in upcoming if e.id in mine]
    tasks = list(EventTask.objects.filter(assignee=user).exclude(status=EventTask.Status.DONE)
                 .exclude(event__status=Event.Status.CANCELLED).select_related('event')
                 .order_by('due_date', 'id'))
    squads = commanded_squad_ids(user)
    points = earned(user_stats([user.pk])[user.pk])
    level = level_for(points)

    overdue = []
    if squads:
        ended = Event.objects.filter(status=Event.Status.PUBLISHED, organizer_squad__in=squads,
                                     ends_at__lt=now).select_related('report').order_by('ends_at')
        overdue = [e for e in ended if report_state(e)[1]]
    pending, submitted = [], []
    if can_review_events(user):
        pending = list(Event.objects.filter(status=Event.Status.PENDING).order_by('starts_at'))
        submitted = list(Event.objects.filter(report__status='submitted').order_by('starts_at'))

    # подсказки: самое срочное первым
    hints = []

    def hint(text, label, to):
        hints.append({'text': text, **_link(label, to)})

    if overdue:
        hint(f'Командир, отчёт по «{overdue[0].title}» просрочен. Непорядок.', 'Сдать отчёт',
             f'/events/{overdue[0].id}')
    if pending:
        hint(f'Мероприятий на согласовании: {len(pending)}. Люди ждут.', 'Посмотреть', f'/events/{pending[0].id}')
    if submitted:
        hint(f'Отчётов на проверке: {len(submitted)}.', 'Проверить', f'/events/{submitted[0].id}')
    today = timezone.localdate()
    urgent = [t for t in tasks if t.due_date and t.due_date <= today + timedelta(days=1)]
    if urgent:
        hint(f'Задача «{urgent[0].title}» горит.', 'Открыть', f'/events/{urgent[0].event_id}')
    soon = [e for e in registered if e.starts_at <= now + timedelta(days=2)]
    if soon:
        hint(f'«{soon[0].title}» уже {_when(soon[0])}. Не проспи.', 'Подробности', f'/events/{soon[0].id}')
    if available:
        hint(f'«{available[0].title}» {_when(available[0])}, а ты ещё не записан.', 'Записаться',
             f'/events/{available[0].id}')
    if level['next_name']:
        hint(f'До уровня «{level["next_name"]}» осталось баллов: {level["next_min_points"] - points}.',
             'Моя бойцовка', '/profile')

    topics = [
        _topic('register', 'Записаться',
               'Вот куда можно записаться. Выбирай и не тяни.' if available
               else 'Сейчас записываться некуда. Отдыхай, пока можно.',
               [_event_link(e) for e in available[:LIMIT]]),
        _topic('mine', 'Мои дела',
               f'Записей впереди: {len(registered)}, задач в работе: {len(tasks)}.' if registered or tasks
               else 'Ни записей, ни задач. Подозрительно тихо.',
               [_event_link(e) for e in registered[:LIMIT]]
               + [_link(f'Задача: {t.title}', f'/events/{t.event_id}') for t in tasks[:LIMIT]]),
        _topic('about', 'Обо мне',
               f'Уровень «{level["name"]}», баллов за всё время: {points}.'
               + (f' До «{level["next_name"]}»: {level["next_min_points"] - points}.' if level['next_name'] else ''),
               [_link('Моя бойцовка', '/profile'), _link('Рейтинг', '/rating')]),
        _topic('points', 'Как получить баллы',
               'Записался, пришёл, тебя отметили: баллы твои. Обычно участнику 10, организатору 20, '
               'победителю 30. Без отметки о присутствии баллов нет.',
               [_link('Мероприятия', '/events')]),
    ]
    if squads:
        to_fill = [e for e in upcoming if any(can_register_squad_members(user, e, s) for s in squads)]
        topics.append(_topic('squad', 'Заявить бойцов',
                             'Открой мероприятие и жми «Заявить бойцов».' if to_fill else 'Пока заявлять некуда.',
                             [_event_link(e) for e in to_fill[:LIMIT]]))
        topics.append(_topic('reports', 'Мои отчёты',
                             f'Просрочено отчётов: {len(overdue)}. Разберись.' if overdue
                             else 'Просроченных отчётов нет. Уважаю.',
                             [_event_link(e) for e in overdue[:LIMIT]] + [_link('Отчётность', '/reports')]))
    if can_review_events(user):
        topics.append(_topic('review', 'Что проверить',
                             f'На согласовании: {len(pending)}, отчётов на проверке: {len(submitted)}.',
                             [_event_link(e) for e in (pending + submitted)[:LIMIT]]))
    if squads or can_create_hq_events(user):
        topics.append(_topic('create', 'Создать мероприятие', 'Дело хорошее. Заполняй.',
                             [_link('Новое мероприятие', '/events/new')]))

    name = user.first_name or user.username
    greeting = f'{name}, привет. Докладываю обстановку.' if hints else f'{name}, привет. Всё спокойно.'
    return {'greeting': greeting, 'hints': hints, 'topics': topics}
