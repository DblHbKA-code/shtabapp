"""Структура Штаба: отряды, должности в Штабе, членство бойцов в отрядах."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class Squad(models.Model):
    class Direction(models.TextChoices):
        SSHO = 'ssho', 'ССхО - сельскохозяйственный'
        SSO = 'sso', 'ССО - строительный'
        SPO = 'spo', 'СПО - педагогический'
        SSERVO = 'sservo', 'ССервО - сервисный'
        SPUTO = 'sputo', 'СПутО - путинный'
        SEO = 'seo', 'СЭО - энергетический'
        SOP = 'sop', 'СОП - проводников'
        SMO = 'smo', 'СМО - медицинский'
        OTHER = 'other', 'Другое'

    name = models.CharField('название', max_length=150, unique=True)
    direction = models.CharField('направление', max_length=16, choices=Direction.choices)
    emblem = models.ImageField(
        'эмблема', upload_to='squads/', null=True, blank=True,
        help_text='Значок отряда на бойцовке. Без картинки рисуется нашивка с названием.',
    )
    founded_year = models.PositiveSmallIntegerField('год основания', null=True, blank=True)
    description = models.TextField('описание', blank=True)
    is_active = models.BooleanField('действующий', default=True)

    class Meta:
        verbose_name = 'отряд'
        verbose_name_plural = 'отряды'
        ordering = ['name']

    def __str__(self) -> str:
        return self.name


class Membership(models.Model):
    """Состоит ли пользователь в отряде и в какой должности."""

    class Position(models.TextChoices):
        COMMANDER = 'commander', 'Командир'
        COMMISSAR = 'commissar', 'Комиссар'
        METHODIST = 'methodist', 'Методист'
        PRESS_HEAD = 'press_head', 'Руководитель пресс-службы'
        FIGHTER = 'fighter', 'Боец'
        CANDIDATE = 'candidate', 'Кандидат'

    COMMAND_POSITIONS = (
        Position.COMMANDER, Position.COMMISSAR, Position.METHODIST, Position.PRESS_HEAD,
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='memberships', verbose_name='пользователь',
    )
    squad = models.ForeignKey(
        Squad, on_delete=models.CASCADE, related_name='memberships', verbose_name='отряд',
    )
    position = models.CharField(
        'должность', max_length=16, choices=Position.choices, default=Position.FIGHTER,
    )
    joined_at = models.DateField('дата вступления', auto_now_add=True)
    left_at = models.DateField('дата выхода', null=True, blank=True)
    is_active = models.BooleanField('действует', default=True)

    class Meta:
        verbose_name = 'членство в отряде'
        verbose_name_plural = 'членство в отрядах'
        ordering = ['squad', 'user__last_name', 'user__first_name']
        constraints = [
            # Боец одновременно состоит только в одном отряде
            models.UniqueConstraint(
                fields=['user'], condition=Q(is_active=True), name='one_active_squad_per_user',
            ),
        ]

    @property
    def is_command(self) -> bool:
        return self.position in self.COMMAND_POSITIONS

    def __str__(self) -> str:
        return f'{self.user} - {self.get_position_display()} ({self.squad})'


class HQPosition(models.Model):
    """Должность пользователя в Штабе."""

    class Role(models.TextChoices):
        COMMANDER = 'commander', 'Командир Штаба'
        COMMISSAR = 'commissar', 'Комиссар Штаба'
        METHODIST = 'methodist', 'Методист Штаба'
        PRESS_HEAD = 'press_head', 'Руководитель пресс-службы Штаба'
        DIRECTION_HEAD = 'direction_head', 'Руководитель направления'
        SPECIALIST = 'specialist', 'Специалист Штаба'

    LEADERSHIP_ROLES = (Role.COMMANDER, Role.COMMISSAR, Role.METHODIST, Role.PRESS_HEAD)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='hq_positions', verbose_name='пользователь',
    )
    role = models.CharField('должность', max_length=16, choices=Role.choices)
    direction = models.CharField(
        'направление работы', max_length=100, blank=True,
        help_text='Для руководителей направлений и специалистов: спорт, творчество, ДОБРО…',
    )
    # Направление РСО для руководителя направления: определяет пиктограмму на его лычке (рис. 4 Положения).
    # Пока в Штабе только руководители ССхО и СЭО.
    class RsoDirection(models.TextChoices):
        SSHO = 'ssho', 'ССхО'
        SEO = 'seo', 'СЭО'

    rso_direction = models.CharField(
        'направление РСО', max_length=8, choices=RsoDirection.choices, blank=True,
        help_text='Только для руководителя направления: какая лычка у него на бойцовке.',
    )
    started_at = models.DateField('с', auto_now_add=True)
    is_active = models.BooleanField('действует', default=True)

    class Meta:
        verbose_name = 'должность в Штабе'
        verbose_name_plural = 'должности в Штабе'
        ordering = ['role', 'user__last_name']

    @property
    def is_leadership(self) -> bool:
        return self.role in self.LEADERSHIP_ROLES

    def clean(self):
        # одинаковое правило для админки и API: у руководителя направления направление обязательно
        if self.role == self.Role.DIRECTION_HEAD and not self.rso_direction:
            raise ValidationError({'rso_direction': 'Укажите направление: ССхО или СЭО.'})
        if self.role != self.Role.DIRECTION_HEAD:
            self.rso_direction = ''

    def __str__(self) -> str:
        suffix = f' ({self.direction})' if self.direction else ''
        return f'{self.get_role_display()}{suffix}: {self.user}'
