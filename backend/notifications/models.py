"""Уведомления внутри системы и подписки на Web Push."""

from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Kind(models.TextChoices):
        EVENT_NEW = 'event_new', 'Новое мероприятие'
        EVENT_REGISTERED = 'event_registered', 'Вас записали на мероприятие'
        EVENT_REMINDER = 'event_reminder', 'Напоминание о мероприятии'
        EVENT_CANCELLED = 'event_cancelled', 'Мероприятие отменено'
        TASK_ASSIGNED = 'task_assigned', 'Новая задача'
        TASK_DUE = 'task_due', 'Срок задачи'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications', verbose_name='кому',
    )
    kind = models.CharField('тип', max_length=24, choices=Kind.choices)
    title = models.CharField('заголовок', max_length=200)
    body = models.CharField('текст', max_length=500, blank=True)
    url = models.CharField('ссылка', max_length=200, blank=True)
    # ключ против повторов: напоминание об одном мероприятии приходит один раз
    key = models.CharField('ключ', max_length=100, blank=True)
    created_at = models.DateTimeField('создано', auto_now_add=True)
    read_at = models.DateTimeField('прочитано', null=True, blank=True)

    class Meta:
        verbose_name = 'уведомление'
        verbose_name_plural = 'уведомления'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['user', 'read_at'])]
        constraints = [
            models.UniqueConstraint(fields=['user', 'key'], condition=~models.Q(key=''), name='notification_once_per_key'),
        ]

    def __str__(self) -> str:
        return f'{self.user}: {self.title}'


class PushSubscription(models.Model):
    """Подписка браузера/телефона на Web Push (одна на устройство)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='push_subscriptions', verbose_name='кто',
    )
    endpoint = models.URLField('endpoint', max_length=500, unique=True)
    p256dh = models.CharField(max_length=200)
    auth = models.CharField(max_length=100)
    user_agent = models.CharField('устройство', max_length=300, blank=True)
    created_at = models.DateTimeField('подписан', auto_now_add=True)

    class Meta:
        verbose_name = 'push-подписка'
        verbose_name_plural = 'push-подписки'

    def __str__(self) -> str:
        return f'{self.user}: {self.user_agent[:40]}'
