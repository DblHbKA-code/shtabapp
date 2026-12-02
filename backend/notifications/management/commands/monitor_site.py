"""Проверка сайта раз в минуту с оповещением о сбое (отдельный контейнер monitor)."""

import os
import time

from django.core.management.base import BaseCommand, CommandError

from notifications.monitor import Watcher, is_healthy, send_alert


class Command(BaseCommand):
    help = 'Следит за /api/health/ и шлёт оповещение, если сайт упал'

    def add_arguments(self, parser):
        parser.add_argument('--url', default='http://web/api/health/')
        parser.add_argument('--every', type=int, default=60, help='период проверки, секунд')

    def handle(self, *args, url, every, **options):
        webhook = os.environ.get('ALERT_WEBHOOK_URL', '')
        token = os.environ.get('ALERT_TELEGRAM_TOKEN', '')
        chat = os.environ.get('ALERT_TELEGRAM_CHAT', '')
        if not (webhook or (token and chat)):
            raise CommandError('Задайте ALERT_WEBHOOK_URL или ALERT_TELEGRAM_TOKEN и ALERT_TELEGRAM_CHAT в .env')

        def notify(text: str) -> None:
            self.stdout.write(text)
            try:
                send_alert(text, webhook, token, chat)
            except Exception as exc:  # noqa: BLE001 - оповещение не должно ронять монитор
                self.stderr.write(f'не удалось отправить оповещение: {exc}')

        self.stdout.write(f'монитор: {url} каждые {every} с')
        watcher = Watcher(notify)
        while True:
            watcher.check(is_healthy(url))
            time.sleep(every)
