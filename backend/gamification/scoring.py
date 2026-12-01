"""Подсчёт баллов, достижений и уровней.

Правила:
- баллы за мероприятие начисляются за отметку присутствия на опубликованном
  мероприятии; сколько - зависит от роли (участник / организатор / победитель);
- значок мероприятия = та же отметка присутствия;
- бонусы за достижения и ручные начисления Штаба добавляются к заработанному;
- рейтинг и уровень считаются по заработанным баллам, покупки их не уменьшают;
- баланс для персонализации = заработано за всё время − потрачено на оформление;
- сезон = учебный год (1 сентября - 31 августа), по дате мероприятия; бонусы
  за достижения учитываются только во «всё время».
"""

from dataclasses import dataclass, field
from datetime import date, datetime, time

from django.db.models import Case, Count, IntegerField, Q, Sum, When
from django.utils import timezone

from events.models import Event, Participation

from .models import Achievement, Level, OwnedCosmetic, PointsAdjustment

POINTS_BY_ROLE = Case(
    When(role=Participation.Role.WINNER, then='event__points_winner'),
    When(role=Participation.Role.ORGANIZER, then='event__points_organizer'),
    default='event__points_participant',
    output_field=IntegerField(),
)


def season_bounds(today: date | None = None) -> tuple[datetime, datetime]:
    """Начало и конец текущего учебного года (aware datetime)."""
    today = today or timezone.localdate()
    start_year = today.year if today.month >= 9 else today.year - 1
    tz = timezone.get_current_timezone()
    start = datetime.combine(date(start_year, 9, 1), time.min, tzinfo=tz)
    end = datetime.combine(date(start_year + 1, 9, 1), time.min, tzinfo=tz)
    return start, end


def season_label(today: date | None = None) -> str:
    start, end = season_bounds(today)
    return f'{start.year}/{end.year}'


def earning_participations():
    """Отметки, за которые положены баллы и значок."""
    return Participation.objects.filter(attended=True, event__status=Event.Status.PUBLISHED)


def _period(qs, field_name, period):
    if period == 'season':
        start, end = season_bounds()
        qs = qs.filter(**{f'{field_name}__gte': start, f'{field_name}__lt': end})
    return qs


@dataclass
class UserStats:
    event_points: int = 0
    attended: int = 0
    spheres: int = 0
    organized: int = 0
    won: int = 0
    adjustments: int = 0
    achievements: list = field(default_factory=list)  # [(Achievement, achieved, progress)]

    @property
    def achievement_bonus(self) -> int:
        return sum(a.bonus_points for a, achieved, _ in self.achievements if achieved)


def _rule_value(stats: UserStats, rule: str) -> int:
    return {
        Achievement.Rule.ATTENDED: stats.attended,
        Achievement.Rule.SPHERES: stats.spheres,
        Achievement.Rule.ORGANIZED: stats.organized,
        Achievement.Rule.WON: stats.won,
        Achievement.Rule.POINTS: stats.event_points,
    }[rule]


def user_stats(user_ids, period='all') -> dict[int, UserStats]:
    """Статистика по пользователям за период ('all' или 'season')."""
    user_ids = list(user_ids)
    result = {uid: UserStats() for uid in user_ids}
    parts = _period(earning_participations().filter(user_id__in=user_ids), 'event__starts_at', period)
    for row in parts.values('user_id').annotate(
        points=Sum(POINTS_BY_ROLE),
        attended=Count('id'),
        spheres=Count('event__sphere', distinct=True),
        organized=Count('id', filter=Q(role=Participation.Role.ORGANIZER)),
        won=Count('id', filter=Q(role=Participation.Role.WINNER)),
    ):
        s = result[row['user_id']]
        s.event_points, s.attended, s.spheres = row['points'] or 0, row['attended'], row['spheres']
        s.organized, s.won = row['organized'], row['won']

    adjustments = _period(PointsAdjustment.objects.filter(user_id__in=user_ids), 'created_at', period)
    for row in adjustments.values('user_id').annotate(total=Sum('amount')):
        result[row['user_id']].adjustments = row['total'] or 0

    if period == 'all':
        rules = list(Achievement.objects.filter(is_active=True))
        for s in result.values():
            s.achievements = [
                (a, _rule_value(s, a.rule) >= a.threshold, min(_rule_value(s, a.rule), a.threshold))
                for a in rules
            ]
    return result


def earned(stats: UserStats) -> int:
    return stats.event_points + stats.adjustments + stats.achievement_bonus


def spent(user_id) -> int:
    return OwnedCosmetic.objects.filter(user_id=user_id).aggregate(n=Sum('price'))['n'] or 0


def balance(user_id) -> int:
    return earned(user_stats([user_id])[user_id]) - spent(user_id)


def level_for(points: int) -> dict:
    levels = list(Level.objects.all())
    current = None
    nxt = None
    for lv in levels:
        if points >= lv.min_points:
            current = lv
        elif nxt is None:
            nxt = lv
    return {
        'name': current.name if current else '-',
        'min_points': current.min_points if current else 0,
        'next_name': nxt.name if nxt else None,
        'next_min_points': nxt.min_points if nxt else None,
    }


def squad_points(period='all') -> dict[int, int]:
    """Баллы отрядов: баллы бойцов, заработанные в составе отряда, + начисления отряду."""
    totals: dict[int, int] = {}
    parts = _period(earning_participations().filter(squad__isnull=False), 'event__starts_at', period)
    for row in parts.values('squad_id').annotate(points=Sum(POINTS_BY_ROLE)):
        totals[row['squad_id']] = row['points'] or 0
    adjustments = _period(PointsAdjustment.objects.filter(squad__isnull=False), 'created_at', period)
    for row in adjustments.values('squad_id').annotate(total=Sum('amount')):
        totals[row['squad_id']] = totals.get(row['squad_id'], 0) + (row['total'] or 0)
    return totals
