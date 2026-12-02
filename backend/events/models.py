"""Мероприятия: создание, согласование, запись, отметка присутствия, задачи."""

from django.conf import settings
from django.db import models
from django.utils import timezone


class Sphere(models.Model):
    """Сфера мероприятия. Справочник, Штаб дополняет его в админке."""

    name = models.CharField('название', max_length=100, unique=True)
    order = models.PositiveSmallIntegerField('порядок', default=100)
    is_active = models.BooleanField('используется', default=True)

    class Meta:
        verbose_name = 'сфера мероприятия'
        verbose_name_plural = 'сферы мероприятий'
        ordering = ['order', 'name']

    def __str__(self) -> str:
        return self.name


class Event(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Черновик'
        PENDING = 'pending', 'На согласовании'
        PUBLISHED = 'published', 'Опубликовано'
        REJECTED = 'rejected', 'Отклонено'
        CANCELLED = 'cancelled', 'Отменено'

    class RegistrationMode(models.TextChoices):
        COMMAND = 'command', 'Заявляет командный состав'
        SELF = 'self', 'Бойцы записываются сами'
        BOTH = 'both', 'Оба варианта'

    title = models.CharField('название', max_length=200)
    description = models.TextField('описание', blank=True)
    sphere = models.ForeignKey(Sphere, on_delete=models.PROTECT, verbose_name='сфера')
    location = models.CharField('место проведения', max_length=255)
    starts_at = models.DateTimeField('начало')
    ends_at = models.DateTimeField('окончание')

    organizer_squad = models.ForeignKey(
        'org.Squad', on_delete=models.PROTECT, null=True, blank=True,
        related_name='organized_events', verbose_name='отряд-организатор',
        help_text='Пусто - мероприятие Штаба.',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name='created_events', verbose_name='создал',
    )

    status = models.CharField('статус', max_length=16, choices=Status.choices, default=Status.DRAFT)
    review_comment = models.TextField('комментарий Штаба', blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='reviewed_events', verbose_name='согласовал',
    )
    reviewed_at = models.DateTimeField('дата согласования', null=True, blank=True)

    capacity = models.PositiveIntegerField('лимит участников', null=True, blank=True)
    registration_mode = models.CharField(
        'запись', max_length=16, choices=RegistrationMode.choices, default=RegistrationMode.BOTH,
    )
    open_to_all_squads = models.BooleanField(
        'открыто для всех отрядов', default=True,
        help_text='Для отрядных мероприятий: если выключено, записаться могут только бойцы отряда-организатора.',
    )

    # геймификация: стоимость по ролям и значок (без картинки рисуется автозначок)
    points_participant = models.PositiveSmallIntegerField('баллы участнику', default=10)
    points_organizer = models.PositiveSmallIntegerField('баллы организатору', default=20)
    points_winner = models.PositiveSmallIntegerField('баллы победителю', default=30)
    badge = models.ImageField('значок', upload_to='badges/', null=True, blank=True)

    created_at = models.DateTimeField('создано', auto_now_add=True)
    updated_at = models.DateTimeField('изменено', auto_now=True)

    DEFAULT_POINTS = {'points_participant': 10, 'points_organizer': 20, 'points_winner': 30}

    class Meta:
        verbose_name = 'мероприятие'
        verbose_name_plural = 'мероприятия'
        ordering = ['starts_at']
        indexes = [
            models.Index(fields=['status', 'starts_at'], name='event_status_start_idx'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(ends_at__gte=models.F('starts_at')),
                name='event_ends_after_start',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.title} ({self.starts_at:%d.%m.%Y})'

    @property
    def is_hq_event(self) -> bool:
        return self.organizer_squad_id is None

    @property
    def has_started(self) -> bool:
        return timezone.now() >= self.starts_at

    @property
    def has_ended(self) -> bool:
        return timezone.now() >= self.ends_at


class Participation(models.Model):
    class Role(models.TextChoices):
        PARTICIPANT = 'participant', 'Участник'
        ORGANIZER = 'organizer', 'Организатор'
        WINNER = 'winner', 'Победитель / призёр'

    event = models.ForeignKey(
        Event, on_delete=models.CASCADE, related_name='participations', verbose_name='мероприятие',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='participations', verbose_name='участник',
    )
    # Отряд на момент записи: если боец потом перейдёт, история не изменится
    squad = models.ForeignKey(
        'org.Squad', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='participations', verbose_name='отряд',
    )
    role = models.CharField('роль', max_length=16, choices=Role.choices, default=Role.PARTICIPANT)
    attended = models.BooleanField('присутствовал', default=False)
    marked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+', verbose_name='отметил',
    )
    marked_at = models.DateTimeField('когда отмечено', null=True, blank=True)
    registered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+', verbose_name='записал',
    )
    created_at = models.DateTimeField('записан', auto_now_add=True)

    class Meta:
        verbose_name = 'участие'
        verbose_name_plural = 'участие в мероприятиях'
        ordering = ['squad__name', 'user__last_name', 'user__first_name']
        indexes = [
            # баллы, значки и рейтинги: отметки присутствия конкретного бойца
            models.Index(fields=['user', 'attended'], name='participation_user_att_idx'),
        ]
        constraints = [
            models.UniqueConstraint(fields=['event', 'user'], name='one_participation_per_event'),
        ]

    def __str__(self) -> str:
        return f'{self.user} - {self.event}'


class EventTask(models.Model):
    class Status(models.TextChoices):
        TODO = 'todo', 'К выполнению'
        IN_PROGRESS = 'in_progress', 'В работе'
        DONE = 'done', 'Готово'

    event = models.ForeignKey(
        Event, on_delete=models.CASCADE, related_name='tasks', verbose_name='мероприятие',
    )
    title = models.CharField('задача', max_length=255)
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='event_tasks', verbose_name='ответственный',
    )
    due_date = models.DateField('срок', null=True, blank=True)
    status = models.CharField('статус', max_length=16, choices=Status.choices, default=Status.TODO)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        related_name='+', verbose_name='создал',
    )
    created_at = models.DateTimeField('создано', auto_now_add=True)

    class Meta:
        verbose_name = 'задача'
        verbose_name_plural = 'задачи по мероприятиям'
        ordering = ['due_date', 'id']
        indexes = [
            # «мои задачи» и напоминания по срокам
            models.Index(fields=['assignee', 'status', 'due_date'], name='task_assignee_status_idx'),
        ]

    def __str__(self) -> str:
        return self.title
