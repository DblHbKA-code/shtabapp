from django.core.management.base import BaseCommand

from notifications.events import send_reminders


class Command(BaseCommand):
    help = 'Напоминания: мероприятие в ближайшие сутки, срок задачи завтра (повторно не шлёт)'

    def handle(self, *args, **options):
        self.stdout.write(f'отправлено уведомлений: {send_reminders()}')
