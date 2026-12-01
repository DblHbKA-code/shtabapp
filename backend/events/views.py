from django.db import transaction
from django.db.models import Count, Prefetch, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from config.uploads import validated_image
from notifications import events as notify

from org.models import Membership
from org.permissions import commanded_squad_ids, is_hq_staff

from . import permissions as perms
from .models import Event, EventTask, Participation, Sphere
from .serializers import (
    AttendanceSerializer, EventSerializer, EventTaskSerializer, ParticipationSerializer,
    RegisterSerializer, RejectSerializer, SphereSerializer, self_registration_error,
)


class SphereViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = Sphere.objects.filter(is_active=True)
    serializer_class = SphereSerializer
    pagination_class = None


class EventViewSet(viewsets.ModelViewSet):
    """Мероприятия.

    Фильтры: scope=upcoming|past, status, sphere, organizer_squad, hq=1 (только Штаб),
    mine=1 (куда записан я), pending=1 (ждут согласования).
    """

    serializer_class = EventSerializer

    def get_queryset(self):
        user = self.request.user
        qs = Event.objects.select_related('sphere', 'organizer_squad', 'created_by', 'report').annotate(
            participants_count=Count('participations', distinct=True),
            attended_count=Count('participations', filter=Q(participations__attended=True), distinct=True),
        ).prefetch_related(Prefetch(
            'participations', queryset=Participation.objects.filter(user=user),
            to_attr='my_participations',
        )).order_by('starts_at', 'id')

        # Черновики и неопубликованные видят авторы, командный состав отряда и Штаб
        if not is_hq_staff(user):
            qs = qs.filter(
                Q(status__in=[Event.Status.PUBLISHED, Event.Status.CANCELLED])
                | Q(created_by=user)
                | Q(organizer_squad__in=commanded_squad_ids(user))
            )

        params = self.request.query_params
        now = timezone.now()
        if params.get('scope') == 'upcoming':
            qs = qs.filter(ends_at__gte=now).order_by('starts_at')
        elif params.get('scope') == 'past':
            qs = qs.filter(ends_at__lt=now).order_by('-starts_at', '-id')
        if params.get('status'):
            qs = qs.filter(status=params['status'])
        if params.get('pending') == '1':
            qs = qs.filter(status=Event.Status.PENDING)
        if params.get('sphere'):
            qs = qs.filter(sphere_id=params['sphere'])
        if params.get('organizer_squad'):
            qs = qs.filter(organizer_squad_id=params['organizer_squad'])
        if params.get('hq') == '1':
            qs = qs.filter(organizer_squad__isnull=True)
        if params.get('mine') == '1':
            qs = qs.filter(participations__user=user)
        return qs

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['with_permissions'] = self.action != 'list'
        return ctx

    def get_object(self):
        event = super().get_object()
        if not perms.can_view_event(self.request.user, event):
            raise PermissionDenied('Мероприятие недоступно.')
        return event

    def _fresh(self, event):
        """Мероприятие с аннотациями для ответа."""
        return self.get_serializer(self.get_queryset().get(pk=event.pk)).data

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        event = serializer.save(created_by=request.user, status=Event.Status.DRAFT)
        return Response(self._fresh(event), status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        event = self.get_object()
        if not perms.can_edit_event(request.user, event):
            raise PermissionDenied('Нет прав на редактирование.')
        serializer = self.get_serializer(event, data=request.data, partial=kwargs.get('partial', False))
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(self._fresh(event))

    def destroy(self, request, *args, **kwargs):
        event = self.get_object()
        if not perms.can_edit_event(request.user, event):
            raise PermissionDenied('Нет прав на удаление.')
        if event.status not in (Event.Status.DRAFT, Event.Status.REJECTED):
            raise ValidationError('Удалить можно только черновик. Опубликованное мероприятие отмените.')
        event.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    # --- жизненный цикл ---

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        """Черновик → опубликовано (Штаб) или на согласование (отряд)."""
        event = self.get_object()
        if not perms.can_edit_event(request.user, event):
            raise PermissionDenied('Нет прав.')
        if event.status not in (Event.Status.DRAFT, Event.Status.REJECTED):
            raise ValidationError('Мероприятие уже отправлено.')
        if event.is_hq_event or perms.can_review_events(request.user):
            event.status = Event.Status.PUBLISHED
            event.reviewed_by, event.reviewed_at = request.user, timezone.now()
        else:
            event.status = Event.Status.PENDING
        event.review_comment = ''
        event.save()
        if event.status == Event.Status.PUBLISHED:
            notify.event_published(event, request.user)
        return Response(self._fresh(event))

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        event = self.get_object()
        if not perms.can_review_events(request.user):
            raise PermissionDenied('Согласовывает Штаб.')
        if event.status != Event.Status.PENDING:
            raise ValidationError('Мероприятие не ждёт согласования.')
        event.status = Event.Status.PUBLISHED
        event.reviewed_by, event.reviewed_at = request.user, timezone.now()
        event.review_comment = request.data.get('comment', '')
        event.save()
        notify.event_published(event, request.user)
        return Response(self._fresh(event))

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        event = self.get_object()
        if not perms.can_review_events(request.user):
            raise PermissionDenied('Согласовывает Штаб.')
        if event.status != Event.Status.PENDING:
            raise ValidationError('Мероприятие не ждёт согласования.')
        data = RejectSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        event.status = Event.Status.REJECTED
        event.review_comment = data.validated_data['comment']
        event.reviewed_by, event.reviewed_at = request.user, timezone.now()
        event.save()
        return Response(self._fresh(event))

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        event = self.get_object()
        if not perms.can_edit_event(request.user, event):
            raise PermissionDenied('Нет прав.')
        was_published = event.status == Event.Status.PUBLISHED
        event.status = Event.Status.CANCELLED
        event.save(update_fields=['status', 'updated_at'])
        if was_published:
            notify.event_cancelled(event, request.user)
        return Response(self._fresh(event))

    @action(detail=True, methods=['post', 'delete'], parser_classes=[MultiPartParser])
    def badge(self, request, pk=None):
        """Загрузить (multipart, поле image) или убрать значок мероприятия."""
        event = self.get_object()
        if not perms.can_edit_event(request.user, event):
            raise PermissionDenied('Значок загружает организатор.')
        if request.method == 'DELETE':
            event.badge.delete(save=True)
        else:
            event.badge = validated_image(request)
            event.save(update_fields=['badge', 'updated_at'])
        return Response(self._fresh(event))

    # --- участники ---

    @action(detail=True, methods=['get', 'post'])
    def participants(self, request, pk=None):
        event = self.get_object()
        if request.method == 'GET':
            qs = event.participations.select_related('user', 'squad')
            return Response(ParticipationSerializer(qs, many=True).data)

        data = RegisterSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        user_ids = data.validated_data.get('user_ids')

        with transaction.atomic():
            # блокируем мероприятие, чтобы параллельные записи не превысили лимит
            event = Event.objects.select_for_update().get(pk=event.pk)
            taken = event.participations.count()

            if not user_ids:  # запись самого себя
                error = self_registration_error(request.user, event)
                if error:
                    raise ValidationError(error)
                if event.participations.filter(user=request.user).exists():
                    raise ValidationError('Вы уже записаны.')
                if event.capacity is not None and taken >= event.capacity:
                    raise ValidationError('Мест больше нет.')
                membership = Membership.objects.filter(user=request.user, is_active=True).first()
                created = [Participation.objects.create(
                    event=event, user=request.user, registered_by=request.user,
                    squad_id=membership.squad_id if membership else None,
                )]
            else:  # командный состав заявляет бойцов
                memberships = Membership.objects.filter(
                    user_id__in=set(user_ids), is_active=True,
                ).select_related('user')
                found = {m.user_id: m for m in memberships}
                missing = set(user_ids) - set(found)
                if missing:
                    raise ValidationError('Некоторые пользователи не состоят в отрядах.')
                for m in found.values():
                    if not perms.can_register_squad_members(request.user, event, m.squad_id):
                        raise PermissionDenied(f'Нельзя заявить бойца отряда «{m.squad}».')
                already = set(event.participations.filter(
                    user_id__in=found).values_list('user_id', flat=True))
                new = [m for uid, m in found.items() if uid not in already]
                if event.capacity is not None and taken + len(new) > event.capacity:
                    raise ValidationError(f'Свободных мест: {max(event.capacity - taken, 0)}.')
                created = [
                    Participation.objects.create(
                        event=event, user=m.user, squad_id=m.squad_id, registered_by=request.user,
                    )
                    for m in new
                ]
                notify.participants_registered(event, created, request.user)
        return Response(ParticipationSerializer(created, many=True).data,
                        status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['delete'], url_path=r'participants/(?P<participation_id>\d+)')
    def remove_participant(self, request, pk=None, participation_id=None):
        event = self.get_object()
        p = get_object_or_404(event.participations, pk=participation_id)
        is_self = p.user_id == request.user.pk
        if is_self:
            if event.has_started:
                raise ValidationError('Мероприятие уже началось, отписаться нельзя.')
        elif not (
            perms.can_mark_attendance(request.user, event, p.squad_id)
            or (p.squad_id and perms.can_register_squad_members(request.user, event, p.squad_id))
        ):
            raise PermissionDenied('Нет прав.')
        if p.attended:
            raise ValidationError('Сначала снимите отметку о присутствии.')
        p.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post'])
    def attendance(self, request, pk=None):
        """Массовая отметка присутствия: {items: [{id, attended, role?}]}."""
        event = self.get_object()
        data = AttendanceSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        items = {i['id']: i for i in data.validated_data['items']}
        participations = list(event.participations.filter(pk__in=items))
        if len(participations) != len(items):
            raise ValidationError('Участник не найден в этом мероприятии.')
        for p in participations:
            if not perms.can_mark_attendance(request.user, event, p.squad_id):
                raise PermissionDenied(
                    'Отмечать присутствие можно после начала мероприятия и только для своего отряда.'
                )
        now = timezone.now()
        with transaction.atomic():
            for p in participations:
                item = items[p.id]
                p.attended = item['attended']
                if 'role' in item:
                    p.role = item['role']
                p.marked_by, p.marked_at = request.user, now
                p.save(update_fields=['attended', 'role', 'marked_by', 'marked_at'])
        qs = event.participations.select_related('user', 'squad')
        return Response(ParticipationSerializer(qs, many=True).data)

    # --- задачи ---

    @action(detail=True, methods=['get', 'post'])
    def tasks(self, request, pk=None):
        event = self.get_object()
        if request.method == 'GET':
            qs = event.tasks.select_related('assignee', 'event')
            return Response(EventTaskSerializer(qs, many=True).data)
        if not perms.can_manage_tasks(request.user, event):
            raise PermissionDenied('Нет прав на задачи этого мероприятия.')
        serializer = EventTaskSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task = serializer.save(event=event, created_by=request.user)
        notify.task_assigned(task, request.user)
        return Response(EventTaskSerializer(task).data, status=status.HTTP_201_CREATED)


class EventTaskViewSet(mixins.UpdateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    serializer_class = EventTaskSerializer
    queryset = EventTask.objects.select_related('event', 'assignee')

    def perform_update(self, serializer):
        task = serializer.instance
        user = self.request.user
        if perms.can_manage_tasks(user, task.event):
            old_assignee = task.assignee_id
            task = serializer.save()
            if task.assignee_id != old_assignee:
                notify.task_assigned(task, user)
            return
        # ответственный может только менять статус своей задачи
        if task.assignee_id == user.pk and set(serializer.validated_data) <= {'status'}:
            serializer.save()
            return
        raise PermissionDenied('Нет прав на изменение задачи.')

    def perform_destroy(self, task):
        if not perms.can_manage_tasks(self.request.user, task.event):
            raise PermissionDenied('Нет прав на удаление задачи.')
        task.delete()

    @action(detail=False, methods=['get'])
    def mine(self, request):
        qs = self.get_queryset().filter(assignee=request.user).exclude(
            status=EventTask.Status.DONE,
        ).exclude(event__status=Event.Status.CANCELLED).order_by('due_date', 'event__starts_at')
        return Response(EventTaskSerializer(qs, many=True).data)
