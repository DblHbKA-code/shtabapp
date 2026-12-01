"""API геймификации: профиль-бойцовка, рейтинги, ручные начисления.

Персонализация - looks.py, целина и экс-нашивки - insignia.py.
Начисляет баллы и присваивает экс-нашивки руководство Штаба. Профили и рейтинги видят все.
"""

from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.decorators import api_view
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from accounts.models import User
from org.models import HQPosition, Membership, Squad
from org.permissions import is_hq_leadership

from . import looks, scoring
from .insignia import ExPatchSerializer, ex_candidates
from .models import Chevron, PointsAdjustment


def _media(request, file):
    return request.build_absolute_uri(file.url) if file else None


def _rank(rows, key='points'):
    """Места с общими местами при равных баллах: 1, 2, 2, 4."""
    rows.sort(key=lambda r: (-r[key], r.get('full_name') or r.get('name')))
    for i, row in enumerate(rows):
        row['rank'] = rows[i - 1]['rank'] if i and rows[i - 1][key] == row[key] else i + 1
    return rows


def _nick(look: dict) -> dict:
    """Как показывать имя: префикс, суффикс, цвет, статус."""
    return {k: look[k] for k in ('prefix', 'suffix', 'nick_color', 'title')}


def fighter_rating(period: str, squad_id: int | None = None) -> list[dict]:
    memberships = Membership.objects.filter(is_active=True, squad__is_active=True).select_related('user', 'squad')
    if squad_id:
        memberships = memberships.filter(squad_id=squad_id)
    memberships = list(memberships)
    ids = [m.user_id for m in memberships]
    stats = scoring.user_stats(ids, period)
    styles = looks.looks_for(ids)
    return _rank([
        {
            'user_id': m.user_id, 'full_name': m.user.full_name, 'squad_id': m.squad_id,
            'squad_name': m.squad.name, 'position_display': m.get_position_display(),
            'points': scoring.earned(stats[m.user_id]), 'attended': stats[m.user_id].attended,
            'nick': _nick(styles[m.user_id]),
        }
        for m in memberships
    ])


# --- знаки отличия по Положению о символике РСО ---

def position_patches(membership, hq_positions) -> list[dict]:
    """Должностные нашивки над левым карманом (п. 2.3.4): не больше двух.

    Уровень определяет число лычек: отряд - 1, Штаб вуза - 2.
    Бойцы носят нашивку «ЛСО» со значком своего направления, кандидаты - без нашивки.
    """
    patches = []
    for p in hq_positions:
        if p.role == HQPosition.Role.DIRECTION_HEAD and p.rso_direction:
            # руководитель направления: пиктограмма своего направления и лычки уровня Штаба
            patches.append({'level': 'hq', 'role': 'direction_head', 'direction': p.rso_direction,
                            'label': f'Руководитель направления {p.get_rso_direction_display()}'})
            continue
        role = p.role if p.role in HQPosition.LEADERSHIP_ROLES else 'staff'  # работник штаба
        patches.append({'level': 'hq', 'role': role, 'direction': None, 'label': p.get_role_display()})
    if membership and membership.position != Membership.Position.CANDIDATE:
        patches.append({
            'level': 'squad', 'role': membership.position, 'direction': membership.squad.direction,
            'label': membership.get_position_display(),
        })
    return patches[:2]


def chevrons(request) -> dict:
    return {
        c.key: {'title': c.title, 'image': _media(request, c.image)}
        for c in Chevron.objects.all()
    }


@api_view(['GET'])
def profile(request, user_id):
    target = request.user if user_id == 'me' else get_object_or_404(User, pk=user_id, is_active=True)
    is_self = target.pk == request.user.pk
    leadership = is_hq_leadership(request.user)
    privileged = is_self or leadership

    membership = target.memberships.filter(is_active=True).select_related('squad').first()
    hq_positions = list(target.hq_positions.filter(is_active=True))
    all_time = scoring.user_stats([target.pk])[target.pk]
    season = scoring.user_stats([target.pk], 'season')[target.pk]
    earned_all = scoring.earned(all_time)

    rank = None
    if membership:
        rating = fighter_rating('season')
        mine = next((r for r in rating if r['user_id'] == target.pk), None)
        rank = {'place': mine['rank'], 'of': len(rating)} if mine else None

    participations = list(scoring.earning_participations().filter(user=target)
                          .select_related('event__sphere').order_by('event__starts_at'))
    semesters = list(target.labor_semesters.select_related('squad').order_by('year'))
    look = looks.looks_for([target.pk])[target.pk]

    data = {
        'user': {
            'id': target.pk, 'full_name': target.full_name, 'first_name': target.first_name,
            'last_name': target.last_name, 'study_group': target.study_group,
        },
        'squad': {
            'id': membership.squad_id, 'name': membership.squad.name,
            'direction': membership.squad.direction,
            'direction_display': membership.squad.get_direction_display(),
            'emblem': _media(request, membership.squad.emblem),
            'founded_year': membership.squad.founded_year,
        } if membership else None,
        'position': {'value': membership.position, 'display': membership.get_position_display()}
        if membership else None,
        'joined_year': membership.joined_at.year if membership else None,
        'hq_positions': [
            {'role': p.role, 'role_display': p.get_role_display(), 'direction': p.direction}
            for p in hq_positions
        ],
        'season': scoring.season_label(),
        'points': {
            'season': scoring.earned(season),
            'all_time': earned_all,
            'balance': earned_all - scoring.spent(target.pk) if privileged else None,
        },
        'rank': rank,
        'level': scoring.level_for(earned_all),
        'look': look,
        'insignia': {
            'position_patches': position_patches(membership, hq_positions),
            'ex_patches': ExPatchSerializer(target.ex_patches.all(), many=True).data,
            # один кирпич за год (п. 2.4.1), снизу вверх
            'bricks': sorted({s.year for s in semesters}),
            'semester_patches': [
                {'id': s.id, 'squad_name': s.squad.name, 'year': s.year, 'location': s.location,
                 'employer': s.employer, 'project': s.project}
                for s in semesters
            ],
            'chevrons': chevrons(request),
        },
        'badges': [
            {
                'event_id': p.event_id, 'title': p.event.title, 'starts_at': p.event.starts_at,
                'sphere_name': p.event.sphere.name, 'image': _media(request, p.event.badge),
                'role': p.role, 'role_display': p.get_role_display(),
            }
            for p in participations
        ],
        'worn_badge_ids': looks.worn_badges(target.pk, [p.event_id for p in participations]),
        'achievements': [
            {
                'id': a.id, 'title': a.title, 'description': a.description, 'icon': a.icon,
                'achieved': achieved, 'progress': progress, 'threshold': a.threshold,
                'bonus_points': a.bonus_points,
            }
            for a, achieved, progress in all_time.achievements
        ],
        'adjustments': [
            {'amount': a.amount, 'comment': a.comment, 'created_at': a.created_at}
            for a in target.points_adjustments.all()[:20]
        ] if privileged else None,
        'can_adjust': leadership,
        'ex_candidates': ex_candidates(target) if leadership else None,
    }
    return Response(data)


# --- рейтинги ---

def _period(request):
    period = request.query_params.get('period', 'season')
    if period not in ('season', 'all'):
        raise ValidationError({'period': 'season или all'})
    return period


@api_view(['GET'])
def rating_fighters(request):
    squad = request.query_params.get('squad')
    return Response({
        'season': scoring.season_label(),
        'results': fighter_rating(_period(request), int(squad) if squad and squad.isdigit() else None),
    })


@api_view(['GET'])
def rating_squads(request):
    period = _period(request)
    totals = scoring.squad_points(period)
    members = {}
    for m in Membership.objects.filter(is_active=True).values_list('squad_id', flat=True):
        members[m] = members.get(m, 0) + 1
    rows = []
    for s in Squad.objects.filter(is_active=True):
        points, count = totals.get(s.id, 0), members.get(s.id, 0)
        rows.append({
            'squad_id': s.id, 'name': s.name, 'direction_display': s.get_direction_display(),
            'emblem': _media(request, s.emblem), 'points': points, 'members': count,
            'per_member': round(points / count, 1) if count else 0,
        })
    return Response({'season': scoring.season_label(), 'results': _rank(rows)})


# --- ручные начисления ---

class AdjustmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = PointsAdjustment
        fields = ('id', 'user', 'squad', 'amount', 'comment', 'created_at')
        read_only_fields = ('created_at',)

    def validate(self, attrs):
        if bool(attrs.get('user')) == bool(attrs.get('squad')):
            raise serializers.ValidationError('Укажите либо бойца, либо отряд.')
        if attrs['amount'] == 0:
            raise serializers.ValidationError({'amount': 'Ноль баллов начислять незачем.'})
        return attrs


@api_view(['POST'])
def adjust_points(request):
    if not is_hq_leadership(request.user):
        raise PermissionDenied('Начисляет баллы руководство Штаба.')
    serializer = AdjustmentSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save(created_by=request.user)
    return Response(serializer.data, status=status.HTTP_201_CREATED)
