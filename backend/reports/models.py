"""Отчёты по мероприятиям.

Один отчёт на мероприятие, его пишет организатор. Участники берутся из отметок
присутствия, поэтому в отчёте хранится только то, чего нет в мероприятии:
описание, ссылки на посты и число внешних участников.
"""

from datetime import timedelta

from django.conf import settings
from django.db import models

REPORT_DEADLINE = timedelta(days=3)


class Report(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Черновик'
        SUBMITTED = 'submitted', 'На проверке'
        RETURNED = 'returned', 'На доработке'
        ACCEPTED = 'accepted', 'Принят'

    event = models.OneToOneField(
        'events.Event', on_delete=models.CASCADE, related_name='report', verbose_name='мероприятие',
    )
    description = models.TextField('описание', blank=True)
    links = models.JSONField('ссылки на посты', default=list, blank=True)
    external_participants = models.PositiveIntegerField('внешних участников', default=0)

    status = models.CharField('статус', max_length=16, choices=Status.choices, default=Status.DRAFT)
    review_comment = models.TextField('комментарий проверяющего', blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+', verbose_name='проверил',
    )
    reviewed_at = models.DateTimeField('проверено', null=True, blank=True)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+', verbose_name='сдал',
    )
    submitted_at = models.DateTimeField('сдано', null=True, blank=True)
    created_at = models.DateTimeField('создано', auto_now_add=True)
    updated_at = models.DateTimeField('изменено', auto_now=True)

    class Meta:
        verbose_name = 'отчёт'
        verbose_name_plural = 'отчёты'
        ordering = ['-event__starts_at']

    def __str__(self) -> str:
        return f'Отчёт: {self.event}'


def report_deadline(event):
    return event.ends_at + REPORT_DEADLINE
