from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """Кто и что изменил через приложение. Записывает middleware, руками не правится."""

    actor = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name='кто', null=True, blank=True,
                              on_delete=models.SET_NULL, related_name='+')
    actor_name = models.CharField('имя на момент действия', max_length=300, blank=True)
    label = models.CharField('действие', max_length=200)
    method = models.CharField('метод', max_length=10)
    path = models.CharField('адрес', max_length=300)
    status_code = models.PositiveSmallIntegerField('код ответа')
    created_at = models.DateTimeField('когда', auto_now_add=True)

    class Meta:
        verbose_name = 'запись журнала'
        verbose_name_plural = 'журнал действий'
        ordering = ['-created_at', '-id']
        indexes = [models.Index(fields=['actor', '-created_at'], name='audit_actor_time_idx')]

    def __str__(self) -> str:
        return f'{self.actor_name}: {self.label}'
