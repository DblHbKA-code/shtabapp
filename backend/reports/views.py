from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from events.models import Event
from events.permissions import can_view_event
from org.permissions import commanded_squad_ids, is_hq_staff

from . import excel
from . import permissions as perms
from .models import Report
from .serializers import ReportRowSerializer, ReportSerializer, ReturnSerializer, report_state
from .stats import Filters, dashboard

XLSX = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'


def xlsx_response(content: bytes, filename: str) -> HttpResponse:
    resp = HttpResponse(content, content_type=XLSX)
    resp['Content-Disposition'] = f'attachment; filename="{filename}"'
    return resp


class ReportViewSet(viewsets.ViewSet):
    """Отчёты адресуются по id мероприятия: /api/reports/{event_id}/.

    Список (?state=missing|draft|submitted|returned|accepted|overdue, from, to, squad, sphere)
    показывает проведённые мероприятия с состоянием их отчётов.
    """

    lookup_value_regex = r'\d+'

    def _event(self, pk) -> Event:
        event = get_object_or_404(
            Event.objects.select_related('sphere', 'organizer_squad', 'report'), pk=pk,
        )
        if not can_view_event(self.request.user, event):
            raise PermissionDenied('Мероприятие недоступно.')
        return event

    def _data(self, event):
        event = Event.objects.select_related('sphere', 'organizer_squad', 'report').get(pk=event.pk)
        return ReportSerializer(event, context={'request': self.request}).data

    # --- список и карточка ---

    def list(self, request):
        user = request.user
        filters = Filters(user, request.query_params) if is_hq_staff(user) or commanded_squad_ids(user) else None
        if filters is None:
            raise PermissionDenied('Отчёты доступны Штабу и командному составу.')
        events = filters.events()
        if filters.squads is not None:
            # в списке отчётов командир видит только мероприятия своего отряда
            events = events.filter(organizer_squad__in=filters.squads)
        events = events.annotate(attended_count=Count(
            'participations', filter=Q(participations__attended=True), distinct=True,
        )).order_by('-starts_at', '-id')

        state = request.query_params.get('state')
        rows = list(events)
        if state:
            def keep(e):
                status, overdue = report_state(e)
                return overdue if state == 'overdue' else status == state
            rows = [e for e in rows if keep(e)]
        return Response(ReportRowSerializer(rows, many=True).data)

    def retrieve(self, request, pk=None):
        event = self._event(pk)
        if event.status != Event.Status.PUBLISHED or not event.has_ended:
            raise ValidationError('Отчёт доступен после окончания опубликованного мероприятия.')
        return Response(self._data(event))

    def partial_update(self, request, pk=None):
        event = self._event(pk)
        if not perms.can_write_report(request.user, event):
            raise PermissionDenied('Отчёт пишет организатор после окончания мероприятия.')
        report = getattr(event, 'report', None)
        if report and report.status not in (Report.Status.DRAFT, Report.Status.RETURNED):
            raise ValidationError('Отчёт уже сдан. Изменить его можно после возврата на доработку.')
        serializer = ReportSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        if report is None:
            report = Report(event=event)
        for field, value in serializer.validated_data.items():
            setattr(report, field, value)
        report.save()
        return Response(self._data(event))

    update = partial_update

    # --- жизненный цикл ---

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        event = self._event(pk)
        if not perms.can_write_report(request.user, event):
            raise PermissionDenied('Отчёт сдаёт организатор после окончания мероприятия.')
        report = getattr(event, 'report', None) or Report(event=event)
        if report.status not in (Report.Status.DRAFT, Report.Status.RETURNED):
            raise ValidationError('Отчёт уже сдан.')
        if not report.description.strip():
            raise ValidationError({'description': 'Добавьте описание мероприятия.'})
        if not event.participations.filter(attended=True).exists() and not report.external_participants:
            raise ValidationError('Нет участников: отметьте присутствие или укажите внешних участников.')
        report.status = Report.Status.SUBMITTED
        report.submitted_by, report.submitted_at = request.user, timezone.now()
        report.save()
        return Response(self._data(event))

    @action(detail=True, methods=['post'])
    def accept(self, request, pk=None):
        event = self._event(pk)
        if not perms.can_review_reports(request.user):
            raise PermissionDenied('Отчёты принимает Штаб.')
        report = getattr(event, 'report', None)
        if report is None or report.status != Report.Status.SUBMITTED:
            raise ValidationError('Отчёт не на проверке.')
        report.status = Report.Status.ACCEPTED
        report.review_comment = ''
        report.reviewed_by, report.reviewed_at = request.user, timezone.now()
        report.save()
        return Response(self._data(event))

    @action(detail=True, methods=['post'], url_path='return')
    def return_report(self, request, pk=None):
        event = self._event(pk)
        if not perms.can_review_reports(request.user):
            raise PermissionDenied('Отчёты проверяет Штаб.')
        report = getattr(event, 'report', None)
        if report is None or report.status not in (Report.Status.SUBMITTED, Report.Status.ACCEPTED):
            raise ValidationError('Вернуть можно сданный или принятый отчёт.')
        data = ReturnSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        report.status = Report.Status.RETURNED
        report.review_comment = data.validated_data['comment']
        report.reviewed_by, report.reviewed_at = request.user, timezone.now()
        report.save()
        return Response(self._data(event))

    # --- сводки и выгрузки ---

    @action(detail=True, methods=['get'])
    def export(self, request, pk=None):
        event = self._event(pk)
        user = request.user
        if not (is_hq_staff(user) or perms.can_write_report(user, event)):
            raise PermissionDenied('Выгрузка доступна организатору и Штабу.')
        if event.status != Event.Status.PUBLISHED or not event.has_ended:
            raise ValidationError('Мероприятие ещё не проведено.')
        fields = excel.parse_fields(request.query_params.get('fields'), excel.EVENT_DEFAULT_FIELDS,
                                    single_event=True)
        return xlsx_response(excel.event_workbook(event, fields), f'otchet-{event.id}.xlsx')

    @action(detail=False, methods=['get'], url_path='export')
    def summary_export(self, request):
        filters = Filters(request.user, request.query_params)
        fields = excel.parse_fields(request.query_params.get('fields'), excel.SUMMARY_DEFAULT_FIELDS,
                                    single_event=False)
        events = filters.events()
        if not events.exists():
            raise ValidationError('Нет проведённых мероприятий по этим условиям.')
        name = 'svodka'
        if filters.date_from or filters.date_to:
            name += f'-{filters.date_from or ""}--{filters.date_to or ""}'
        return xlsx_response(excel.summary_workbook(events, filters, fields), f'{name}.xlsx')

    @action(detail=False, methods=['get'])
    def dashboard(self, request):
        return Response(dashboard(Filters(request.user, request.query_params)))
