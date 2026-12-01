"""Простой планировщик для Docker: раз в N минут рассылает напоминания."""

import time

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from notifications.events import send_reminders


class Command(BaseCommand):
    help = 'Запускает напоминания по кругу (для отдельного контейнера scheduler)'

    def add_arguments(self, parser):
        parser.add_argument('--every', type=int, default=15, help='период в минутах')

    def handle(self, *args, every, **options):
        self.stdout.write(f'планировщик: напоминания каждые {every} мин')
        while True:
            close_old_connections()
            try:
                sent = send_reminders()
                if sent:
                    self.stdout.write(f'отправлено уведомлений: {sent}')
            except Exception as exc:  # noqa: BLE001 - планировщик не должен падать
                self.stderr.write(f'ошибка напоминаний: {exc}')
            time.sleep(every * 60)
