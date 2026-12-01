from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import User


class MeSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    membership = serializers.SerializerMethodField()
    hq_positions = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            'id', 'username', 'last_name', 'first_name', 'middle_name', 'full_name',
            'phone', 'birth_date', 'faculty', 'course', 'study_group', 'photo',
            'must_change_password', 'is_staff', 'membership', 'hq_positions', 'permissions',
        )
        read_only_fields = ('id', 'username', 'must_change_password', 'is_staff')

    def get_membership(self, user):
        m = user.memberships.filter(is_active=True).select_related('squad').first()
        if m is None:
            return None
        return {
            'id': m.id, 'squad_id': m.squad_id, 'squad_name': m.squad.name,
            'position': m.position, 'position_display': m.get_position_display(),
            'is_command': m.is_command,
        }

    def get_hq_positions(self, user):
        return [
            {'id': p.id, 'role': p.role, 'role_display': p.get_role_display(),
             'direction': p.direction}
            for p in user.hq_positions.filter(is_active=True)
        ]

    def get_permissions(self, user):
        from events.permissions import can_create_hq_events, can_review_events
        from org.permissions import commanded_squad_ids, is_hq_leadership, is_hq_staff

        return {
            'is_hq_leadership': is_hq_leadership(user),
            'is_hq_staff': is_hq_staff(user),
            'commanded_squad_ids': sorted(commanded_squad_ids(user)),
            'can_create_hq_events': can_create_hq_events(user),
            'can_review_events': can_review_events(user),
        }


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate_old_password(self, value):
        if not self.context['request'].user.check_password(value):
            raise serializers.ValidationError('Неверный текущий пароль.')
        return value

    def validate(self, attrs):
        if attrs['old_password'] == attrs['new_password']:
            raise serializers.ValidationError(
                {'new_password': 'Новый пароль должен отличаться от текущего.'}
            )
        validate_password(attrs['new_password'], self.context['request'].user)
        return attrs
