from rest_framework import serializers

from org.models import Membership, Squad
from org.permissions import commanded_squad_ids, is_hq_leadership

from . import permissions as perms
from .models import Event, EventTask, Participation, Sphere


class SphereSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sphere
        fields = ('id', 'name')


def active_squad_id(user) -> int | None:
    m = Membership.objects.filter(user=user, is_active=True).only('squad_id').first()
    return m.squad_id if m else None


def self_registration_error(user, event: Event) -> str | None:
    """Почему пользователь не может записаться сам (None - может)."""
    if event.status != Event.Status.PUBLISHED:
        return 'Мероприятие не опубликовано.'
    if event.registration_mode == Event.RegistrationMode.COMMAND:
        return 'На это мероприятие бойцов заявляет командный состав отряда.'
    if event.has_started:
        return 'Запись закрыта: мероприятие уже началось.'
    squad_id = active_squad_id(user)
    if not event.open_to_all_squads and squad_id != event.organizer_squad_id:
        return 'Мероприятие только для бойцов отряда-организатора.'
    return None


class EventSerializer(serializers.ModelSerializer):
    sphere_name = serializers.CharField(source='sphere.name', read_only=True)
    organizer_name = serializers.SerializerMethodField()
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    registration_mode_display = serializers.CharField(
        source='get_registration_mode_display', read_only=True,
    )
    participants_count = serializers.IntegerField(read_only=True)
    attended_count = serializers.IntegerField(read_only=True)
    has_started = serializers.BooleanField(read_only=True)
    has_ended = serializers.BooleanField(read_only=True)
    my_participation = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()
    report = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = (
            'id', 'title', 'description', 'sphere', 'sphere_name', 'location',
            'starts_at', 'ends_at', 'organizer_squad', 'organizer_name', 'created_by_name',
            'status', 'status_display', 'review_comment', 'capacity',
            'registration_mode', 'registration_mode_display', 'open_to_all_squads',
            'participants_count', 'attended_count', 'has_started', 'has_ended',
            'my_participation', 'permissions', 'report',
            'points_participant', 'points_organizer', 'points_winner', 'badge',
        )
        read_only_fields = ('status', 'review_comment', 'badge')

    def get_organizer_name(self, event):
        return event.organizer_squad.name if event.organizer_squad_id else 'Штаб'

    def _user(self):
        return self.context['request'].user

    def get_report(self, event):
        """Краткое состояние отчёта; null - до окончания мероприятия или если оно не опубликовано."""
        from reports.serializers import report_summary  # отчёты зависят от мероприятий, не наоборот

        return report_summary(event)

    def get_my_participation(self, event):
        mine = getattr(event, 'my_participations', None)
        if mine is None:
            mine = list(event.participations.filter(user=self._user()))
        p = mine[0] if mine else None
        return {'id': p.id, 'role': p.role, 'attended': p.attended} if p else None

    def get_permissions(self, event):
        # Детальные права нужны только на странице мероприятия, в списке их не считаем
        if not self.context.get('with_permissions'):
            return None
        user = self._user()
        squads = sorted(commanded_squad_ids(user))
        if is_hq_leadership(user):
            squads = list(Squad.objects.filter(is_active=True).values_list('id', flat=True))
        return {
            'can_edit': perms.can_edit_event(user, event),
            'can_review': event.status == Event.Status.PENDING and perms.can_review_events(user),
            'can_manage_tasks': perms.can_manage_tasks(user, event),
            'self_registration_error': self_registration_error(user, event),
            'registrable_squad_ids': [
                s for s in squads if perms.can_register_squad_members(user, event, s)
            ],
            'can_mark_attendance': (
                event.status == Event.Status.PUBLISHED and event.has_started
                and not perms.participants_locked(event)
                and (perms.can_mark_attendance(user, event, None) or bool(squads))
            ),
        }

    def validate(self, attrs):
        starts = attrs.get('starts_at', getattr(self.instance, 'starts_at', None))
        ends = attrs.get('ends_at', getattr(self.instance, 'ends_at', None))
        if starts and ends and ends < starts:
            raise serializers.ValidationError({'ends_at': 'Окончание раньше начала.'})

        user = self._user()
        if 'organizer_squad' in attrs or self.instance is None:
            squad = attrs.get('organizer_squad')
            if squad is None and not perms.can_create_hq_events(user):
                raise serializers.ValidationError(
                    {'organizer_squad': 'Мероприятия Штаба создают руководство и руководители направлений.'}
                )
            if squad is not None and not (
                is_hq_leadership(user) or squad.id in commanded_squad_ids(user)
            ):
                raise serializers.ValidationError(
                    {'organizer_squad': 'Создавать мероприятия может только командный состав этого отряда.'}
                )
        # Стоимость отрядного мероприятия меняет только Штаб, чтобы отряды не накручивали баллы
        squad = attrs.get('organizer_squad', getattr(self.instance, 'organizer_squad', None))
        if squad is not None and not perms.can_review_events(user):
            for name, default in Event.DEFAULT_POINTS.items():
                current = getattr(self.instance, name, default) if self.instance else default
                if name in attrs and attrs[name] != current:
                    raise serializers.ValidationError(
                        {name: 'Баллы за отрядное мероприятие задаёт Штаб.'}
                    )
        sphere = attrs.get('sphere')
        if sphere is not None and not sphere.is_active and (
            self.instance is None or self.instance.sphere_id != sphere.id
        ):
            raise serializers.ValidationError({'sphere': 'Эта сфера больше не используется.'})
        return attrs


class ParticipationSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source='user.id', read_only=True)
    full_name = serializers.CharField(source='user.full_name', read_only=True)
    squad_name = serializers.CharField(source='squad.name', read_only=True, default=None)
    role_display = serializers.CharField(source='get_role_display', read_only=True)

    class Meta:
        model = Participation
        fields = ('id', 'user_id', 'full_name', 'squad', 'squad_name', 'role', 'role_display',
                  'attended')


class RegisterSerializer(serializers.Serializer):
    """Пусто - записаться самому; user_ids - заявить бойцов отряда."""

    user_ids = serializers.ListField(child=serializers.IntegerField(), required=False)


class AttendanceItemSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    attended = serializers.BooleanField()
    role = serializers.ChoiceField(choices=Participation.Role.choices, required=False)


class AttendanceSerializer(serializers.Serializer):
    items = AttendanceItemSerializer(many=True)


class EventTaskSerializer(serializers.ModelSerializer):
    assignee_name = serializers.CharField(source='assignee.full_name', read_only=True, default=None)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    event_title = serializers.CharField(source='event.title', read_only=True)
    event_starts_at = serializers.DateTimeField(source='event.starts_at', read_only=True)

    class Meta:
        model = EventTask
        fields = ('id', 'event', 'event_title', 'event_starts_at', 'title', 'assignee',
                  'assignee_name', 'due_date', 'status', 'status_display')
        read_only_fields = ('event',)


class RejectSerializer(serializers.Serializer):
    comment = serializers.CharField(min_length=3)
