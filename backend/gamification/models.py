"""Геймификация: уровни, достижения, ручные начисления, персонализация, знаки отличия.

Баллы и значки за мероприятия не хранятся - они вычисляются из отметок
присутствия (events.Participation) и стоимости мероприятия, см. scoring.py.
Здесь хранится только то, что нельзя вычислить.

Знаки отличия на бойцовке следуют «Положению о символике и атрибутике РСО»:
сами знаки (нашивки, кирпичи, годички, значки) не продаются - за баллы
меняется только оформление (цвет, вид куртки, фон профиля и т.п.).
"""

from django.conf import settings
from django.db import models
from django.utils import timezone


class Level(models.Model):
    name = models.CharField('название', max_length=50, unique=True)
    min_points = models.PositiveIntegerField('от баллов', unique=True)

    class Meta:
        verbose_name = 'уровень'
        verbose_name_plural = 'уровни'
        ordering = ['min_points']

    def __str__(self) -> str:
        return f'{self.name} (от {self.min_points})'


class Achievement(models.Model):
    """Достижение. На бойцовке - наградной знак на левом кармане (п. 2.4.3)."""

    class Rule(models.TextChoices):
        ATTENDED = 'attended', 'Посетить мероприятий'
        SPHERES = 'spheres', 'Мероприятия разных сфер'
        ORGANIZED = 'organized', 'Быть организатором'
        WON = 'won', 'Победить / стать призёром'
        POINTS = 'points', 'Набрать баллов за мероприятия'

    title = models.CharField('название', max_length=100)
    description = models.CharField('описание', max_length=255)
    icon = models.CharField('значок (эмодзи)', max_length=8, default='🏅')
    rule = models.CharField('условие', max_length=16, choices=Rule.choices)
    threshold = models.PositiveIntegerField('порог')
    bonus_points = models.PositiveIntegerField('бонус баллов', default=0)
    order = models.PositiveSmallIntegerField('порядок', default=100)
    is_active = models.BooleanField('действует', default=True)

    class Meta:
        verbose_name = 'достижение'
        verbose_name_plural = 'достижения'
        ordering = ['order', 'threshold']

    def __str__(self) -> str:
        return self.title


class PointsAdjustment(models.Model):
    """Ручное начисление или списание баллов Штабом - бойцу или отряду."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True,
        related_name='points_adjustments', verbose_name='боец',
    )
    squad = models.ForeignKey(
        'org.Squad', on_delete=models.CASCADE, null=True, blank=True,
        related_name='points_adjustments', verbose_name='отряд',
    )
    amount = models.IntegerField('баллы', help_text='Отрицательное число - списание.')
    comment = models.CharField('за что', max_length=255)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        related_name='+', verbose_name='начислил',
    )
    created_at = models.DateTimeField('когда', default=timezone.now)

    class Meta:
        verbose_name = 'ручное начисление'
        verbose_name_plural = 'ручные начисления'
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=(models.Q(user__isnull=False, squad__isnull=True)
                           | models.Q(user__isnull=True, squad__isnull=False)),
                name='adjustment_user_xor_squad',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.amount:+d} {self.user or self.squad}: {self.comment}'


# --- персонализация ---

class Cosmetic(models.Model):
    """Элемент оформления, который боец покупает за баллы и надевает."""

    class Kind(models.TextChoices):
        JACKET_COLOR = 'jacket_color', 'Цвет бойцовки'
        WEAR = 'wear', 'Вид куртки'
        NICK_COLOR = 'nick_color', 'Цвет имени'
        PREFIX = 'prefix', 'Префикс'
        SUFFIX = 'suffix', 'Суффикс'
        TITLE = 'title', 'Статус под именем'
        BACKGROUND = 'background', 'Фон профиля'
        FRAME = 'frame', 'Рамка профиля'
        BADGE_SLOTS = 'badge_slots', 'Места для значков'

    # что можно надеть одновременно: по одному каждого вида; места для значков складываются
    EQUIPPABLE = (Kind.JACKET_COLOR, Kind.WEAR, Kind.NICK_COLOR, Kind.PREFIX, Kind.SUFFIX,
                  Kind.TITLE, Kind.BACKGROUND, Kind.FRAME)

    kind = models.CharField('вид', max_length=16, choices=Kind.choices)
    name = models.CharField('название', max_length=60)
    value = models.CharField(
        'значение', max_length=60,
        help_text='Цвет - #rrggbb; вид куртки/фон/рамка - ключ (new, worn, rolled; taiga, …); '
                  'префикс/суффикс/статус - текст; места для значков - число.',
    )
    price = models.PositiveIntegerField('цена в баллах', default=0)
    min_level_points = models.PositiveIntegerField(
        'доступно с баллов', default=0, help_text='Например, золотая рамка - только с уровня «Ветеран».',
    )
    admin_only = models.BooleanField(
        'пасхалка', default=False,
        help_text='Видна всем в каталоге, но купить нельзя: есть у администратора (суперпользователя) '
                  'и у тех, кому выдана в разделе «выданное и купленное».',
    )
    order = models.PositiveSmallIntegerField('порядок', default=100)
    is_active = models.BooleanField('доступно', default=True)

    class Meta:
        verbose_name = 'элемент оформления'
        verbose_name_plural = 'персонализация: каталог'
        ordering = ['kind', 'order', 'price']
        constraints = [
            models.UniqueConstraint(fields=['kind', 'value'], name='cosmetic_unique_value'),
        ]

    def __str__(self) -> str:
        return f'{self.get_kind_display()}: {self.name} - {self.price}'


class OwnedCosmetic(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='owned_cosmetics', verbose_name='боец',
    )
    cosmetic = models.ForeignKey(Cosmetic, on_delete=models.PROTECT, related_name='owners', verbose_name='элемент')
    price = models.PositiveIntegerField('цена на момент покупки')
    purchased_at = models.DateTimeField('куплено', auto_now_add=True)

    class Meta:
        verbose_name = 'элемент у бойца'
        verbose_name_plural = 'персонализация: выданное и купленное'
        constraints = [
            models.UniqueConstraint(fields=['user', 'cosmetic'], name='cosmetic_bought_once'),
        ]

    def __str__(self) -> str:
        return f'{self.user}: {self.cosmetic.name}'


class UserLook(models.Model):
    """Что сейчас надето: по одному элементу каждого вида и значки на куртке."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='look')
    equipped = models.ManyToManyField(Cosmetic, blank=True, related_name='+', verbose_name='надето')
    worn_badges = models.JSONField(
        'значки на куртке', default=list, blank=True,
        help_text='id мероприятий в порядке размещения; пусто - последние полученные.',
    )

    class Meta:
        verbose_name = 'оформление бойца'
        verbose_name_plural = 'персонализация: оформление'

    def __str__(self) -> str:
        return f'Оформление: {self.user}'


# --- шевроны Штаба и РСО (картинки загружаются в админке) ---

class Chevron(models.Model):
    class Key(models.TextChoices):
        RSO = 'rso', 'Шеврон РСО (левый рукав)'
        REGION = 'region', 'Шеврон регионального отделения (левый рукав)'
        HQ = 'hq', 'Шеврон Штаба СО КубГАУ (правый рукав)'

    key = models.CharField('шеврон', max_length=16, choices=Key.choices, unique=True)
    title = models.CharField('подпись', max_length=60, help_text='Показывается, пока картинка не загружена.')
    image = models.ImageField('картинка', upload_to='chevrons/', null=True, blank=True)

    class Meta:
        verbose_name = 'шеврон'
        verbose_name_plural = 'шевроны на бойцовке'
        ordering = ['key']

    def __str__(self) -> str:
        return self.get_key_display()


# --- целина и экс-нашивки ---

class LaborSemester(models.Model):
    """Трудовой семестр (целина) отряда. Даёт отработавшим бойцам кирпич и годичку."""

    squad = models.ForeignKey('org.Squad', on_delete=models.CASCADE, related_name='semesters', verbose_name='отряд')
    year = models.PositiveSmallIntegerField('год')
    location = models.CharField('место дислокации', max_length=150)
    employer = models.CharField('работодатель', max_length=150, blank=True)
    project = models.CharField('трудовой проект', max_length=150, blank=True,
                               help_text='Если отряд работал в рамках всероссийского проекта.')
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name='labor_semesters', verbose_name='отработали',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='+', verbose_name='внёс',
    )
    created_at = models.DateTimeField('внесено', auto_now_add=True)

    class Meta:
        verbose_name = 'трудовой семестр'
        verbose_name_plural = 'трудовые семестры (целина)'
        ordering = ['-year', 'squad__name']
        constraints = [
            models.UniqueConstraint(fields=['squad', 'year'], name='one_semester_per_squad_year'),
        ]

    def __str__(self) -> str:
        return f'{self.squad} - {self.year}, {self.location}'


class ExPatch(models.Model):
    """Экс-нашивка (под левым карманом, п. 2.3.5). Присваивает руководство Штаба."""

    class Kind(models.TextChoices):
        COMMANDER = 'commander', 'Экс-командир'
        COMMISSAR = 'commissar', 'Экс-комиссар'
        METHODIST = 'methodist', 'Экс-мастер / методист'
        PRESS = 'press', 'Экс-пресс-служба'
        DIRECTION_HEAD = 'direction_head', 'Экс-руководитель направления'

    class Level(models.TextChoices):
        SQUAD = 'squad', 'Отряд'
        HQ = 'hq', 'Штаб'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='ex_patches', verbose_name='боец',
    )
    kind = models.CharField('должность', max_length=16, choices=Kind.choices)
    level = models.CharField('уровень', max_length=8, choices=Level.choices, default=Level.SQUAD)
    rso_direction = models.CharField(
        'направление РСО', max_length=8, blank=True,
        help_text='Для экс-руководителя направления: ssho или seo (пиктограмма на нашивке).',
    )
    year_from = models.PositiveSmallIntegerField('с года')
    year_to = models.PositiveSmallIntegerField('по год')
    awarded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='+', verbose_name='присвоил',
    )
    awarded_at = models.DateTimeField('присвоено', auto_now_add=True)

    class Meta:
        verbose_name = 'экс-нашивка'
        verbose_name_plural = 'экс-нашивки'
        ordering = ['-year_to']
        constraints = [
            # на куртке только одна экс-нашивка одного типа
            models.UniqueConstraint(fields=['user', 'kind', 'level'], name='one_ex_patch_per_type'),
        ]

    def __str__(self) -> str:
        return f'{self.get_kind_display()} ({self.get_level_display()}) {self.year_from}-{self.year_to}: {self.user}'
