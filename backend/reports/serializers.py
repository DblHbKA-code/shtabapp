from django.utils import timezone
from rest_framework import serializers

from events.models import Event

from . import permissions as perms
from .models import Report, report_deadline

MISSING = 'missing'
STATUS_LABELS = {MISSING: 'Не сдан', **dict(Report.Status.choices)}


def get_report(event: Event) -> Report | None:
    return getattr(event, 'report', None)  # нет отчёта — getattr вернёт None


def report_state(event: Event) -> tuple[str, bool]:
    """(статус отчёта или 'missing', просрочен ли)."""
    report = get_report(event)
    status = report.status if report else MISSING
    overdue = (
        status in (MISSING, Report.Status.DRAFT, Report.Status.RETURNED)
        and timezone.now() > report_deadline(event)
    )
    return status, overdue


def report_summary(event: Event) -> dict | None:
    """Для карточки мероприятия: есть ли отчёт и не просрочен ли он."""
    if event.status != Event.Status.PUBLISHED or not event.has_ended:
        return None
    status, overdue = report_state(event)
    return {
        'status': status,
        'status_display': STATUS_LABELS[status],
        'deadline': report_deadline(event),
        'overdue': overdue,
    }


class ReportRowSerializer(serializers.ModelSerializer):
    """Строка в списке отчётов: мероприятие и состояние его отчёта."""

    event_id = serializers.IntegerField(source='id')
    organizer_name = serializers.SerializerMethodField()
    sphere_name = serializers.CharField(source='sphere.name')
    attended_count = serializers.IntegerField()
    report = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = ('event_id', 'title', 'starts_at', 'ends_at', 'location', 'sphere_name',
                  'organizer_name', 'attended_count', 'report')

    def get_organizer_name(self, event):
        return event.organizer_squad.name if event.organizer_squad_id else 'Штаб'

    def get_report(self, event):
        return report_summary(event)


class LinksField(serializers.ListField):
    child = serializers.URLField(max_length=500)
    max_length = 20


class ReportSerializer(serializers.Serializer):
    """Отчёт вместе с данными мероприятия. Работает и когда отчёта ещё нет."""

    # редактируемое
    description = serializers.CharField(allow_blank=True, required=False)
    links = LinksField(required=False)
    external_participants = serializers.IntegerField(min_value=0, max_value=100000, required=False)

    def to_representation(self, event: Event):
        user = self.context['request'].user
        report = get_report(event)
        status, overdue = report_state(event)
        attended = [
            {'id': p.id, 'full_name': p.user.full_name, 'squad_name': p.squad.name if p.squad else None,
             'role': p.role, 'role_display': p.get_role_display()}
            for p in event.participations.filter(attended=True).select_related('user', 'squad')
        ]
        external = report.external_participants if report else 0
        can_write = perms.can_write_report(user, event)
        return {
            'event': {
                'id': event.id, 'title': event.title, 'starts_at': event.starts_at,
                'ends_at': event.ends_at, 'location': event.location,
                'sphere_name': event.sphere.name,
                'organizer_name': event.organizer_squad.name if event.organizer_squad_id else 'Штаб',
            },
            'exists': report is not None,
            'description': report.description if report else '',
            'links': report.links if report else [],
            'external_participants': external,
            'participants': attended,
            'participants_count': len(attended),
            'total_participants': len(attended) + external,
            'status': status,
            'status_display': STATUS_LABELS[status],
            'review_comment': report.review_comment if report else '',
            'reviewed_by_name': report.reviewed_by.full_name if report and report.reviewed_by else None,
            'submitted_by_name': report.submitted_by.full_name if report and report.submitted_by else None,
            'submitted_at': report.submitted_at if report else None,
            'deadline': report_deadline(event),
            'overdue': overdue,
            'permissions': {
                'can_edit': can_write and status in (MISSING, Report.Status.DRAFT, Report.Status.RETURNED),
                'can_submit': can_write and status in (MISSING, Report.Status.DRAFT, Report.Status.RETURNED),
                'can_accept': status == Report.Status.SUBMITTED and perms.can_review_reports(user),
                'can_return': status in (Report.Status.SUBMITTED, Report.Status.ACCEPTED)
                and perms.can_review_reports(user),
            },
        }


class ReturnSerializer(serializers.Serializer):
    comment = serializers.CharField(min_length=3)
