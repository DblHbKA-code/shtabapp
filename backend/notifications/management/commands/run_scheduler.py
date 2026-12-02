"""Простой планировщик для Docker: напоминания каждые N минут и ежедневная чистка ленты."""

import time
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import close_old_connections
from django.utils import timezone

from notifications.events import cleanup_notifications, send_reminders


class Command(BaseCommand):
    help = 'Запускает напоминания по кругу (для отдельного контейнера scheduler)'

    def add_arguments(self, parser):
        parser.add_argument('--every', type=int, default=15, help='период в минутах')

    def handle(self, *args, every, **options):
        self.stdout.write(f'планировщик: напоминания каждые {every} мин, чистка ленты раз в сутки')
        last_cleanup = None
        while True:
            close_old_connections()
            try:
                sent = send_reminders()
                if sent:
                    self.stdout.write(f'отправлено уведомлений: {sent}')
                if last_cleanup is None or timezone.now() - last_cleanup > timedelta(days=1):
                    deleted = cleanup_notifications()
                    last_cleanup = timezone.now()
                    if deleted:
                        self.stdout.write(f'удалено старых уведомлений: {deleted}')
            except Exception as exc:  # noqa: BLE001 - планировщик не должен падать
                self.stderr.write(f'ошибка планировщика: {exc}')
            time.sleep(every * 60)
