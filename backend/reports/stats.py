"""Выборка мероприятий для сводок и выгрузок и расчёт показателей дашборда.

Считаются только проведённые мероприятия: опубликованные и уже закончившиеся.
Командный состав видит только свой отряд: мероприятия, которые отряд организовал
или на которых были его бойцы, и только участие своих бойцов.
"""

from datetime import date

from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from events.models import Event, Participation
from org.models import Membership, Squad

from .models import Report
from .permissions import stats_squad_scope
from .serializers import MISSING, report_state


class Filters:
    """Параметры запроса: from, to (YYYY-MM-DD), squad, sphere, events (id через запятую)."""

    def __init__(self, user, params):
        self.date_from = self._date(params.get('from'), 'from')
        self.date_to = self._date(params.get('to'), 'to')
        self.sphere = self._int(params.get('sphere'), 'sphere')
        self.event_ids = self._ids(params.get('events'))

        scope = stats_squad_scope(user)
        if scope is not None and not scope:
            raise PermissionDenied('Сводки доступны Штабу и командному составу отрядов.')
        squad = self._int(params.get('squad'), 'squad')
        if squad is not None and scope is not None and squad not in scope:
            raise PermissionDenied('Можно смотреть только свой отряд.')
        # отряды, по которым считаем; None - все
        self.squads: set[int] | None = {squad} if squad is not None else scope

    @staticmethod
    def _date(value, name):
        if not value:
            return None
        try:
            return date.fromisoformat(value)
        except ValueError:
            raise ValidationError({name: 'Дата в формате ГГГГ-ММ-ДД.'})

    @staticmethod
    def _int(value, name):
        if value in (None, ''):
            return None
        try:
            return int(value)
        except ValueError:
            raise ValidationError({name: 'Нужно число.'})

    @staticmethod
    def _ids(value):
        if not value:
            return None
        try:
            return [int(x) for x in value.split(',') if x.strip()]
        except ValueError:
            raise ValidationError({'events': 'Список id через запятую.'})

    def events(self):
        qs = Event.objects.filter(status=Event.Status.PUBLISHED, ends_at__lt=timezone.now())
        if self.date_from:
            qs = qs.filter(starts_at__date__gte=self.date_from)
        if self.date_to:
            qs = qs.filter(starts_at__date__lte=self.date_to)
        if self.sphere:
            qs = qs.filter(sphere_id=self.sphere)
        if self.event_ids is not None:
            qs = qs.filter(id__in=self.event_ids)
        if self.squads is not None:
            qs = qs.filter(
                Q(organizer_squad__in=self.squads)
                | Q(participations__squad__in=self.squads, participations__attended=True)
            ).distinct()
        return qs.select_related('sphere', 'organizer_squad', 'report').order_by('starts_at', 'id')

    def attendances(self, events):
        qs = Participation.objects.filter(event__in=events, attended=True)
        if self.squads is not None:
            qs = qs.filter(squad__in=self.squads)
        return qs


def dashboard(filters: Filters) -> dict:
    events = filters.events()
    event_list = list(events)
    att = filters.attendances(events)

    # отчёты
    report_counts = {s: 0 for s in [MISSING, *Report.Status.values]}
    overdue = []
    for e in event_list:
        status, is_overdue = report_state(e)
        report_counts[status] += 1
        if is_overdue:
            overdue.append({
                'event_id': e.id, 'title': e.title, 'starts_at': e.starts_at,
                'organizer_name': e.organizer_squad.name if e.organizer_squad_id else 'Штаб',
            })
    external = Report.objects.filter(event__in=events).aggregate(n=Sum('external_participants'))['n'] or 0

    # по сферам
    sphere_events = {r['sphere__name']: r['n'] for r in events.values('sphere__name').annotate(n=Count('id', distinct=True))}
    sphere_att = {r['event__sphere__name']: r['n'] for r in att.values('event__sphere__name').annotate(n=Count('id'))}
    by_sphere = sorted(
        ({'sphere': name, 'events': sphere_events.get(name, 0), 'attendances': sphere_att.get(name, 0)}
         for name in set(sphere_events) | set(sphere_att)),
        key=lambda r: (-r['events'], r['sphere']),
    )

    # по месяцам
    month_events = {r['m'].date(): r['n'] for r in events.annotate(m=TruncMonth('starts_at')).values('m').annotate(n=Count('id', distinct=True))}
    month_att = {r['m'].date(): r['n'] for r in att.annotate(m=TruncMonth('event__starts_at')).values('m').annotate(n=Count('id'))}
    by_month = [
        {'month': m.isoformat(), 'events': month_events.get(m, 0), 'attendances': month_att.get(m, 0)}
        for m in sorted(set(month_events) | set(month_att))
    ]

    # по отрядам
    squads = Squad.objects.filter(is_active=True)
    if filters.squads is not None:
        squads = squads.filter(id__in=filters.squads)
    members = dict(Membership.objects.filter(is_active=True, squad__in=squads)
                   .values('squad').annotate(n=Count('id')).values_list('squad', 'n'))
    squad_att = {r['squad']: r for r in att.values('squad').annotate(
        attendances=Count('id'), active=Count('user', distinct=True))}
    organized = dict(events.filter(organizer_squad__in=squads).values('organizer_squad')
                     .annotate(n=Count('id', distinct=True)).values_list('organizer_squad', 'n'))
    by_squad = sorted((
        {
            'squad_id': s.id, 'squad': s.name, 'direction': s.get_direction_display(),
            'members': members.get(s.id, 0),
            'active_members': squad_att.get(s.id, {}).get('active', 0),
            'attendances': squad_att.get(s.id, {}).get('attendances', 0),
            'organized_events': organized.get(s.id, 0),
        } for s in squads
    ), key=lambda r: (-r['attendances'], r['squad']))

    return {
        'totals': {
            'events': len(event_list),
            'attendances': att.count(),
            'unique_participants': att.values('user').distinct().count(),
            'external_participants': external,
        },
        'reports': report_counts,
        'overdue': overdue,
        'by_sphere': by_sphere,
        'by_month': by_month,
        'by_squad': by_squad,
    }
