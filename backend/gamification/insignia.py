"""Знаки отличия, которые выдаёт Штаб или отряд: целина (кирпичи и годички) и экс-нашивки.

Положение о символике РСО:
- целинный кирпич (левый воротник) - один за год работы в отряде;
- годичка-семестровка (правый карман) - за каждый трудовой семестр;
- экс-нашивка (под левым карманом) - присваивается решением, одна каждого типа.
"""

from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.decorators import api_view
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from accounts.models import User
from org.models import HQPosition, Membership
from org.permissions import can_manage_squad, is_hq_leadership

from .models import ExPatch, LaborSemester


class SemesterSerializer(serializers.ModelSerializer):
    squad_name = serializers.CharField(source='squad.name', read_only=True)
    participants = serializers.PrimaryKeyRelatedField(many=True, queryset=User.objects.all(), required=False)
    participant_names = serializers.SerializerMethodField()

    class Meta:
        model = LaborSemester
        fields = ('id', 'squad', 'squad_name', 'year', 'location', 'employer', 'project',
                  'participants', 'participant_names')

    def get_participant_names(self, semester):
        return {u.id: u.full_name for u in semester.participants.all()}

    def validate_year(self, year):
        if not 1950 <= year <= 2100:
            raise serializers.ValidationError('Год вне допустимого диапазона.')
        return year

    def validate(self, attrs):
        squad = attrs.get('squad', getattr(self.instance, 'squad', None))
        users = attrs.get('participants')
        if users is not None:
            # отработать целину мог только тот, кто состоял в отряде (сейчас или раньше)
            allowed = set(Membership.objects.filter(squad=squad).values_list('user_id', flat=True))
            stray = [u.full_name for u in users if u.id not in allowed]
            if stray:
                raise serializers.ValidationError({'participants': f'Не из этого отряда: {", ".join(stray)}.'})
        return attrs


def _semester_or_403(request, pk):
    semester = get_object_or_404(LaborSemester.objects.select_related('squad'), pk=pk)
    if not can_manage_squad(request.user, semester.squad):
        raise PermissionDenied('Целину отряда ведёт его командный состав или Штаб.')
    return semester


@api_view(['GET', 'POST'])
def semesters(request):
    if request.method == 'GET':
        qs = LaborSemester.objects.select_related('squad').prefetch_related('participants')
        if request.query_params.get('squad', '').isdigit():
            qs = qs.filter(squad_id=request.query_params['squad'])
        return Response(SemesterSerializer(qs, many=True).data)
    serializer = SemesterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    if not can_manage_squad(request.user, serializer.validated_data['squad']):
        raise PermissionDenied('Целину отряда ведёт его командный состав или Штаб.')
    if LaborSemester.objects.filter(squad=serializer.validated_data['squad'],
                                    year=serializer.validated_data['year']).exists():
        raise ValidationError({'year': 'Целина отряда за этот год уже внесена.'})
    serializer.save(created_by=request.user)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(['PATCH', 'DELETE'])
def semester_detail(request, pk):
    semester = _semester_or_403(request, pk)
    if request.method == 'DELETE':
        semester.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    data = {k: v for k, v in request.data.items() if k != 'squad'}  # отряд не меняется
    serializer = SemesterSerializer(semester, data=data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)


# --- экс-нашивки ---

EX_KIND_BY_POSITION = {
    Membership.Position.COMMANDER: ExPatch.Kind.COMMANDER,
    Membership.Position.COMMISSAR: ExPatch.Kind.COMMISSAR,
    Membership.Position.METHODIST: ExPatch.Kind.METHODIST,
    Membership.Position.PRESS_HEAD: ExPatch.Kind.PRESS,
}
EX_KIND_BY_HQ_ROLE = {
    HQPosition.Role.COMMANDER: ExPatch.Kind.COMMANDER,
    HQPosition.Role.COMMISSAR: ExPatch.Kind.COMMISSAR,
    HQPosition.Role.METHODIST: ExPatch.Kind.METHODIST,
    HQPosition.Role.PRESS_HEAD: ExPatch.Kind.PRESS,
    HQPosition.Role.DIRECTION_HEAD: ExPatch.Kind.DIRECTION_HEAD,
}


class ExPatchSerializer(serializers.ModelSerializer):
    kind_display = serializers.SerializerMethodField()
    level_display = serializers.CharField(source='get_level_display', read_only=True)

    class Meta:
        model = ExPatch
        fields = ('id', 'user', 'kind', 'kind_display', 'level', 'level_display', 'rso_direction',
                  'year_from', 'year_to')

    def get_kind_display(self, patch):
        label = patch.get_kind_display()
        if patch.kind == ExPatch.Kind.DIRECTION_HEAD and patch.rso_direction:
            label += f' {HQPosition.RsoDirection(patch.rso_direction).label}'
        return label

    def validate(self, attrs):
        if attrs['year_to'] < attrs['year_from']:
            raise serializers.ValidationError({'year_to': 'Конец периода раньше начала.'})
        if attrs['kind'] == ExPatch.Kind.DIRECTION_HEAD:
            if attrs.get('rso_direction') not in HQPosition.RsoDirection.values:
                raise serializers.ValidationError({'rso_direction': 'Укажите направление: ССхО или СЭО.'})
        else:
            attrs['rso_direction'] = ''
        if ExPatch.objects.filter(user=attrs['user'], kind=attrs['kind'], level=attrs['level']).exists():
            raise serializers.ValidationError('Такая экс-нашивка у бойца уже есть (одна каждого типа).')
        return attrs


def ex_candidates(user) -> list[dict]:
    """Подсказки по истории: снятые командные должности, за которые ещё нет экс-нашивки."""
    have = set(user.ex_patches.values_list('kind', 'level'))
    out = []
    for m in user.memberships.filter(is_active=False, position__in=EX_KIND_BY_POSITION):
        kind = EX_KIND_BY_POSITION[m.position]
        if (kind, ExPatch.Level.SQUAD) not in have:
            out.append({'kind': kind, 'level': ExPatch.Level.SQUAD, 'where': m.squad.name,
                        'year_from': m.joined_at.year, 'year_to': (m.left_at or m.joined_at).year})
    for p in user.hq_positions.filter(is_active=False, role__in=EX_KIND_BY_HQ_ROLE):
        kind = EX_KIND_BY_HQ_ROLE[p.role]
        if (kind, ExPatch.Level.HQ) not in have:
            out.append({'kind': kind, 'level': ExPatch.Level.HQ, 'where': 'Штаб',
                        'rso_direction': p.rso_direction,
                        'year_from': p.started_at.year, 'year_to': p.started_at.year})
    return out


@api_view(['POST'])
def award_ex_patch(request):
    if not is_hq_leadership(request.user):
        raise PermissionDenied('Экс-нашивки присваивает руководство Штаба.')
    serializer = ExPatchSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save(awarded_by=request.user)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(['DELETE'])
def revoke_ex_patch(request, pk):
    if not is_hq_leadership(request.user):
        raise PermissionDenied('Экс-нашивки присваивает руководство Штаба.')
    get_object_or_404(ExPatch, pk=pk).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)
