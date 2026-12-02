from rest_framework import serializers

from accounts.models import User

from .models import HQPosition, Membership, Squad


class SquadSerializer(serializers.ModelSerializer):
    direction_display = serializers.CharField(source='get_direction_display', read_only=True)
    members_count = serializers.IntegerField(read_only=True)
    commander = serializers.SerializerMethodField()

    class Meta:
        model = Squad
        fields = (
            'id', 'name', 'direction', 'direction_display', 'emblem', 'founded_year',
            'description', 'is_active', 'members_count', 'commander',
        )

    def get_commander(self, squad):
        # commanders подгружается во viewset через Prefetch, чтобы не было N+1
        commanders = getattr(squad, 'commanders', None)
        if commanders is None:
            commanders = squad.memberships.filter(
                is_active=True, position=Membership.Position.COMMANDER,
            ).select_related('user')
        first = next(iter(commanders), None)
        return first.user.full_name if first else None


class MemberSerializer(serializers.ModelSerializer):
    """Член отряда, публичный вид: без личных данных."""

    user_id = serializers.IntegerField(source='user.id', read_only=True)
    full_name = serializers.CharField(source='user.full_name', read_only=True)
    position_display = serializers.CharField(source='get_position_display', read_only=True)

    class Meta:
        model = Membership
        fields = ('id', 'user_id', 'full_name', 'position', 'position_display', 'joined_at')


class MemberDetailSerializer(MemberSerializer):
    """Для руководства Штаба и командного состава отряда."""

    username = serializers.CharField(source='user.username', read_only=True)
    last_name = serializers.CharField(source='user.last_name', read_only=True)
    first_name = serializers.CharField(source='user.first_name', read_only=True)
    middle_name = serializers.CharField(source='user.middle_name', read_only=True)
    phone = serializers.CharField(source='user.phone', read_only=True)
    faculty = serializers.CharField(source='user.faculty', read_only=True)
    course = serializers.IntegerField(source='user.course', read_only=True)
    study_group = serializers.CharField(source='user.study_group', read_only=True)
    must_change_password = serializers.BooleanField(
        source='user.must_change_password', read_only=True,
    )

    class Meta(MemberSerializer.Meta):
        fields = MemberSerializer.Meta.fields + (
            'username', 'last_name', 'first_name', 'middle_name', 'phone', 'faculty', 'course', 'study_group', 'must_change_password',
        )


class NewAccountSerializer(serializers.Serializer):
    last_name = serializers.CharField(max_length=150)
    first_name = serializers.CharField(max_length=150)
    middle_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=32, required=False, allow_blank=True)
    faculty = serializers.CharField(max_length=200, required=False, allow_blank=True)
    course = serializers.IntegerField(min_value=1, max_value=6, required=False, allow_null=True)
    study_group = serializers.CharField(max_length=50, required=False, allow_blank=True)


class NewMemberSerializer(NewAccountSerializer):
    position = serializers.ChoiceField(
        choices=Membership.Position.choices, default=Membership.Position.FIGHTER,
    )


class MembershipUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Membership
        fields = ('position',)


class HQPositionSerializer(serializers.ModelSerializer):
    user_full_name = serializers.CharField(source='user.full_name', read_only=True)
    role_display = serializers.CharField(source='get_role_display', read_only=True)

    class Meta:
        model = HQPosition
        fields = ('id', 'user', 'user_full_name', 'role', 'role_display', 'direction', 'rso_direction',
                  'started_at', 'is_active')
        read_only_fields = ('started_at', 'is_active')

    def validate(self, attrs):
        role = attrs.get('role', getattr(self.instance, 'role', None))
        rso = attrs.get('rso_direction', getattr(self.instance, 'rso_direction', ''))
        if role == HQPosition.Role.DIRECTION_HEAD and not rso:
            raise serializers.ValidationError({'rso_direction': 'Укажите направление: ССхО или СЭО.'})
        if role != HQPosition.Role.DIRECTION_HEAD:
            attrs['rso_direction'] = ''
        return attrs


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    """Правка анкеты бойца командным составом или Штабом (логин и пароль не меняются)."""

    class Meta:
        model = User
        fields = ('last_name', 'first_name', 'middle_name', 'phone', 'birth_date',
                  'faculty', 'course', 'study_group')
        extra_kwargs = {'course': {'min_value': 1, 'max_value': 6}}


class TransferSerializer(serializers.Serializer):
    squad = serializers.PrimaryKeyRelatedField(queryset=Squad.objects.filter(is_active=True))
    position = serializers.ChoiceField(
        choices=Membership.Position.choices, default=Membership.Position.FIGHTER,
    )


class UserBriefSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    squad = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ('id', 'username', 'full_name', 'squad', 'must_change_password')

    def get_squad(self, user):
        active = [m for m in user.memberships.all() if m.is_active]
        return active[0].squad.name if active else None
